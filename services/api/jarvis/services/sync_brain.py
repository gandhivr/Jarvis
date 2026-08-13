"""Project Brain synchronization service and Memory Agent."""

import argparse
import asyncio
import logging
import os
import sys
import time
from pathlib import Path
from typing import List, Dict, Any

from jarvis.services.llm import LLMService
from jarvis.services.automation import AutomationService, _parse_project_files

logger = logging.getLogger("jarvis.services.sync_brain")


class BrainSyncService:
    def __init__(self, workspace_path: str = "d:\\jarvis") -> None:
        self.workspace = Path(workspace_path).expanduser().resolve()
        self.llm = LLMService()
        self.automation = AutomationService()

    def detect_recent_changes(self, max_age_seconds: int = 600) -> List[str]:
        """
        Scan workspace directory and find files modified within max_age_seconds.
        Skips system folders: .git, .venv, __pycache__, and brain/.
        """
        logger.info(f"Scanning {self.workspace} for files modified in the last {max_age_seconds} seconds...")
        ignore_dirs = {".venv", ".git", "__pycache__", "brain"}
        modified_files = []
        current_time = time.time()

        for root, dirs, files in os.walk(self.workspace):
            # Prune ignored directories in-place to avoid traversing them
            dirs[:] = [d for d in dirs if d not in ignore_dirs]
            
            for file in files:
                file_path = Path(root) / file
                try:
                    mtime = file_path.stat().st_mtime
                    age = current_time - mtime
                    if age <= max_age_seconds:
                        rel_path = file_path.relative_to(self.workspace)
                        modified_files.append(str(rel_path))
                except (OSError, PermissionError) as e:
                    logger.warning(f"Error accessing stat for file {file_path}: {e}")

        logger.info(f"Detected {len(modified_files)} recently modified files: {modified_files}")
        return modified_files

    def _read_brain_file(self, filename: str) -> str:
        path = self.workspace / "brain" / filename
        if path.exists() and path.is_file():
            try:
                return path.read_text(encoding="utf-8", errors="replace")
            except Exception as e:
                logger.warning(f"Failed to read brain file {filename}: {e}")
        return f"(File {filename} is empty or not created yet.)"

    async def sync_memory_agent(self, modified_files: List[str], task_description: str = "Code Modification") -> Dict[str, Any]:
        """
        Invokes the Memory Agent to analyze changes in modified_files and update Project Brain.
        """
        if not modified_files:
            logger.info("No modified files provided for brain sync.")
            return {"success": True, "updated_files": [], "message": "No changes detected."}

        logger.info(f"Syncing Project Brain with modified files: {modified_files}")

        # Construct changes context
        changes_content = []
        for rel_path in modified_files:
            full_path = self.workspace / rel_path
            if full_path.exists() and full_path.is_file():
                try:
                    content = full_path.read_text(encoding="utf-8", errors="replace")
                    # Cap content to prevent token overflow for huge files
                    if len(content) > 10000:
                        content = content[:10000] + "\n... [truncated] ..."
                    changes_content.append(f"--- FILE: {rel_path} ---\n{content}\n")
                except Exception as e:
                    logger.warning(f"Could not read {rel_path} for changes context: {e}")

        changes_text = "\n".join(changes_content)

        # Read existing brain files
        master_mem = self._read_brain_file("master-memory.md")
        mem = self._read_brain_file("memory.md")
        patterns = self._read_brain_file("patterns.md")
        decisions = self._read_brain_file("decisions.md")
        mistakes = self._read_brain_file("mistakes.md")

        memory_prompt = f"""You are the Memory Agent for JARVIS, managing project learning and knowledge preservation.
Review the task performed: {task_description}

Here are the changes that were recently made:
{changes_text}

Here is the current state of Project Brain files:
--- brain/master-memory.md ---
{master_mem}
--- brain/memory.md ---
{mem}
--- brain/patterns.md ---
{patterns}
--- brain/decisions.md ---
{decisions}
--- brain/mistakes.md ---
{mistakes}

Analyze if there are new patterns, decisions, or mistakes that should be updated in the Project Brain based on the changes.
Specify changes needed for:
1. master-memory.md
2. memory.md
3. patterns.md
4. decisions.md
5. mistakes.md

Output your response in the separator format:

--- FILE: brain/filename.md ---
[updated content for the brain file]
--- END FILE ---

Only output file blocks for files that actually need updates. Write the full updated contents of those files.
Output ONLY the file blocks. Do not wrap the response in markdown blocks.
"""
        memory_response = await self.llm.chat([{"role": "user", "content": memory_prompt}], timeout=400.0)
        updated_brain_files = _parse_project_files(memory_response)
        
        updated_files = []
        if updated_brain_files:
            for rel_path, content in updated_brain_files.items():
                if "brain/" in rel_path or rel_path.startswith("brain"):
                    target_path = self.workspace / rel_path
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    target_path.write_text(content, encoding="utf-8")
                    updated_files.append(rel_path)
                    logger.info(f"[MEMORY] Updated brain context file: {rel_path}")
        else:
            logger.info("[MEMORY] No changes to memory files needed.")

        return {
            "success": True,
            "updated_files": updated_files,
            "message": f"Successfully updated {len(updated_files)} brain files." if updated_files else "No changes to brain files needed."
        }


async def main():
    parser = argparse.ArgumentParser(description="Sync Project Brain with recently modified files.")
    parser.add_argument("--age", type=int, default=600, help="Maximum age of modified files to sync (in seconds).")
    parser.add_argument("--task", type=str, default="Manual Sync Command", help="Description of the task performed.")
    args = parser.parse_args()

    service = BrainSyncService()
    modified = service.detect_recent_changes(max_age_seconds=args.age)
    if modified:
        result = await service.sync_memory_agent(modified, task_description=args.task)
        print(result["message"])
    else:
        print("No recently modified files detected. Brain is up to date.")


if __name__ == "__main__":
    # Ensure logs are visible in console when run as script
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    asyncio.run(main())
