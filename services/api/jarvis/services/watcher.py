import logging
import asyncio
import sys
import py_compile
from pathlib import Path
from jarvis.core.config import get_settings
from jarvis.services.llm import LLMService
from jarvis.services.sync_brain import BrainSyncService

logger = logging.getLogger("jarvis.services.watcher")

class WorkspaceWatcherService:
    def __init__(self, workspace_path: str = "d:\\jarvis") -> None:
        self.settings = get_settings()
        self.workspace = Path(workspace_path).expanduser().resolve()
        self.llm = LLMService()
        self.sync_service = BrainSyncService(workspace_path=str(self.workspace))
        self._files_state: dict[str, float] = {}
        self._last_heal_mtime: dict[str, float] = {}
        self._is_running = False
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        if self._is_running:
            return
        self._is_running = True
        self._task = asyncio.create_task(self._watch_loop())
        logger.info("Workspace file watcher daemon started.")

    async def stop(self) -> None:
        self._is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("Workspace file watcher daemon stopped.")

    async def _watch_loop(self) -> None:
        # Initial scan to baseline mtimes
        self._scan_workspace(init=True)
        
        while self._is_running:
            try:
                await asyncio.sleep(self.settings.watcher_poll_interval_seconds)
                if not self.settings.enable_workspace_watcher:
                    continue
                
                modified_files, deleted_files = self._scan_workspace(init=False)
                for file_path in modified_files:
                    await self._handle_modified_file(file_path)
                for file_path in deleted_files:
                    await self._handle_deleted_file(file_path)
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.exception(f"Error in workspace watcher loop: {e}")

    def _scan_workspace(self, init: bool = False) -> tuple[list[str], list[str]]:
        modified = []
        deleted = []
        if not self.workspace.is_dir():
            return modified, deleted

        ignored_names = {
            ".git", ".venv", "node_modules", "dist", "build", 
            "__pycache__", ".pytest_cache", ".gemini", "artifacts"
        }

        allowed_extensions = {ext.strip().lower() for ext in self.settings.codebase_rag_extensions.split(",") if ext.strip()}
        scanned_files = set()

        # Recursively traverse all extensions
        for ext in allowed_extensions:
            glob_pattern = f"*{ext}" if ext.startswith(".") else f"*.{ext}"
            for path in self.workspace.rglob(glob_pattern):
                try:
                    # Exclude check
                    if any(part in ignored_names for part in path.parts):
                        continue
                    if ".gemini" in str(path) or "brain" in path.parts:
                        continue
                    if not path.is_file():
                        continue
                    
                    # Check file modification time
                    mtime = path.stat().st_mtime
                    file_str = str(path)
                    scanned_files.add(file_str)
                    
                    if init:
                        self._files_state[file_str] = mtime
                    else:
                        prev_mtime = self._files_state.get(file_str)
                        if prev_mtime is None or mtime > prev_mtime:
                            self._files_state[file_str] = mtime
                            modified.append(file_str)
                except OSError:
                    continue

        if not init:
            # Check for deletions
            for file_str in list(self._files_state.keys()):
                if file_str not in scanned_files:
                    deleted.append(file_str)
                    self._files_state.pop(file_str, None)
                    if file_str in self._last_heal_mtime:
                        self._last_heal_mtime.pop(file_str, None)

        return modified, deleted

    async def _handle_modified_file(self, file_path: str) -> None:
        p = Path(file_path)
        if not p.is_file():
            return

        logger.info(f"File modification detected: {p.name}")

        # 1. Update Codebase RAG indexer
        from jarvis.db.session import get_session_factory
        from jarvis.services.indexer import CodebaseIndexerService
        session_factory = get_session_factory()
        async with session_factory() as session:
            try:
                indexer = CodebaseIndexerService()
                await indexer._index_file(session, file_path, p.stat().st_mtime)
                await session.commit()
                logger.info(f"Codebase RAG: Re-indexed modified file {p.name}")
            except Exception as e:
                logger.error(f"Codebase RAG: Failed to index modified file {p.name}: {e}")

        # 2. Syntactic Validation & Self-Healing Check (ONLY for Python files)
        if p.suffix.lower() == ".py":
            try:
                py_compile.compile(str(p), doraise=True)
                # If compile passes, trigger simple brain sync to reflect updates
                try:
                    await self.sync_service.sync_memory_agent(
                        [file_path], 
                        task_description=f"Watcher updated: {p.name}"
                    )
                except Exception as e:
                    logger.warning(f"Watcher background sync failed: {e}")
            except py_compile.PyCompileError as e:
                # Compilation failed!
                logger.warning(f"File watcher detected syntax error in {p.name}: {e.msg}")
                
                # Avoid repeating self-healing for the same file state
                current_mtime = self._files_state.get(file_path, 0)
                if self._last_heal_mtime.get(file_path) == current_mtime:
                    logger.info(f"Self-healing already attempted for current state of {p.name}. Skipping.")
                    return

                await self._heal_file(file_path, e.msg)
        else:
            # For non-python files, just run a standard memory agent sync to reflect modifications
            try:
                await self.sync_service.sync_memory_agent(
                    [file_path], 
                    task_description=f"Watcher updated: {p.name}"
                )
            except Exception as e:
                logger.warning(f"Watcher background sync failed: {e}")

    async def _handle_deleted_file(self, file_path: str) -> None:
        p = Path(file_path)
        logger.info(f"File deletion detected: {p.name}")
        
        # 1. Clean up RAG index chunks
        from jarvis.db.session import get_session_factory
        from jarvis.services.indexer import CodebaseIndexerService
        session_factory = get_session_factory()
        async with session_factory() as session:
            try:
                indexer = CodebaseIndexerService()
                await indexer.delete_file_chunks(session, file_path)
                await session.commit()
                logger.info(f"Codebase RAG: Cleaned up index chunks for deleted file {p.name}")
            except Exception as e:
                logger.error(f"Codebase RAG: Failed to delete index chunks for {p.name}: {e}")

        # 2. Trigger memory agent sync to reflect deletion
        try:
            await self.sync_service.sync_memory_agent(
                [file_path], 
                task_description=f"Watcher deleted file: {p.name}"
            )
        except Exception as e:
            logger.warning(f"Watcher background sync failed: {e}")

    async def _heal_file(self, file_path: str, error_msg: str) -> None:
        p = Path(file_path)
        logger.info(f"Initiating self-healing loop for {p.name}...")
        
        # Record this mtime to avoid infinite loops
        current_mtime = self._files_state.get(file_path, 0)
        self._last_heal_mtime[file_path] = current_mtime

        try:
            invalid_code = p.read_text(encoding="utf-8")
        except Exception as e:
            logger.error(f"Failed to read file for healing: {e}")
            return

        healing_prompt = f"""You are JARVIS, an expert software engineer.
The file '{p.name}' failed to compile with the following syntax error:
{error_msg}

Here is the current code content of the file:
--- FILE CONTENT START ---
{invalid_code}
--- FILE CONTENT END ---

Please repair the file to fix this syntax error.
Requirements:
1. Generate ONLY the valid, executable source code of the entire file.
2. Do NOT wrap the code in markdown blocks (such as ```python).
3. Do NOT include any explanations, introductions, or conversational filler.
"""
        try:
            corrected_code = await self.llm.chat(
                [{"role": "user", "content": healing_prompt}], 
                timeout=180.0
            )
            # Clean formatting blocks if the LLM output wrapped it
            corrected_code = corrected_code.strip()
            if corrected_code.startswith("```"):
                lines = corrected_code.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                corrected_code = "\n".join(lines).strip()

            # Verify the fixed code before saving
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w", encoding="utf-8") as temp_file:
                temp_file.write(corrected_code)
                temp_path = temp_file.name
            try:
                py_compile.compile(temp_path, doraise=True)
                p.write_text(corrected_code, encoding="utf-8")
                logger.info(f"Self-healing successfully repaired syntax in {p.name}.")
                
                # Update files state to the newly written mtime
                self._files_state[file_path] = p.stat().st_mtime
                
                # Sync Brain Memory
                await self.sync_service.sync_memory_agent(
                    [file_path], 
                    task_description=f"Watcher background self-healing syntax in: {p.name}"
                )
            except py_compile.PyCompileError as verify_err:
                logger.error(f"Self-healing generated invalid code for {p.name}: {verify_err.msg}")
            finally:
                try:
                    Path(temp_path).unlink()
                except Exception:
                    pass

        except Exception as e:
            logger.exception(f"Unexpected error during watcher self-healing for {p.name}: {e}")
