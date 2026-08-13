"""Universal Code Writer Service."""

import logging
from pathlib import Path
import sys
import asyncio
import py_compile
import tempfile

from jarvis.services.llm import LLMService
from jarvis.services.automation import AutomationService
from jarvis.core.exceptions import ValidationError

logger = logging.getLogger("jarvis.services.coder")


def _clean_code(code: str) -> str:
    code = code.strip()
    if code.startswith("```"):
        lines = code.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        code = "\n".join(lines).strip()
    return code


def _verify_code(code: str, language: str) -> tuple[bool, str]:
    lang_lower = language.lower()
    if lang_lower in ("python", "py"):
        try:
            with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w", encoding="utf-8") as temp_file:
                temp_file.write(code)
                temp_path = temp_file.name
            try:
                py_compile.compile(temp_path, doraise=True)
                return True, "Success"
            except py_compile.PyCompileError as e:
                return False, f"Python Syntax Error: {e.msg}"
            finally:
                try:
                    Path(temp_path).unlink()
                except Exception:
                    pass
        except Exception as e:
            return True, f"Verification skipped: {e}"
    elif lang_lower in ("html", "htm"):
        if "<html" not in code.lower() and "<!doctype" not in code.lower():
            return False, "HTML code lacks standard <html> or <!DOCTYPE html> structure."
    return True, "Success"


class CoderService:
    def __init__(self) -> None:
        self.llm = LLMService()
        self.automation = AutomationService()

    async def write_code(
        self,
        prompt: str,
        language: str,
        file_path: str = None,
    ) -> dict:
        """
        Generate complete source code for a prompt in any language.
        If file_path is specified, writes it to disk.
        """
        # Check if the query is visual or web-oriented to inject the custom design system
        is_visual = False
        prompt_lower = prompt.lower()
        visual_keywords = {"web", "website", "page", "site", "ui", "gui", "dashboard", "app", "html", "css", "frontend", "front-end", "interface", "portfolio", "landing"}
        if language.lower() in {"html", "css", "javascript", "typescript", "jsx", "tsx"} or any(kw in prompt_lower for kw in visual_keywords):
            is_visual = True

        design_system_instructions = ""
        if is_visual:
            python_exe = sys.executable
            script_path = Path("D:/jarvis/.agent/skills/ui-ux-pro-max/scripts/search.py")
            if script_path.exists():
                try:
                    logger.info("Running local ui-ux-pro-max search for query: %s", prompt)
                    proc = await asyncio.create_subprocess_exec(
                        python_exe,
                        str(script_path),
                        prompt,
                        "--design-system",
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                    )
                    stdout, stderr = await proc.communicate()
                    if proc.returncode == 0:
                        ds_output = stdout.decode("utf-8", errors="ignore")
                        design_system_instructions = f"\nHere is a recommended premium design system tailored specifically for this request. You MUST follow this design system to create a professional, visually stunning, and unique user experience:\n\n{ds_output}\n"
                    else:
                        logger.warning("ui-ux-pro-max search exited with error: %s", stderr.decode("utf-8", errors="ignore"))
                except Exception as e:
                    logger.warning("Failed to run local ui-ux-pro-max search: %s", e)

        # Codebase RAG context lookup
        rag_context = ""
        from jarvis.core.config import get_settings
        settings = get_settings()
        if settings.enable_codebase_rag:
            try:
                from jarvis.db.session import get_session_factory
                from jarvis.services.indexer import CodebaseIndexerService
                session_factory = get_session_factory()
                async with session_factory() as session:
                    indexer = CodebaseIndexerService()
                    # Find top 4 similar blocks for code guidance
                    rag_results = await indexer.search_codebase(session, query=prompt, top_k=4)
                    good_chunks = [r for r in rag_results if r.get("similarity", 0) >= 0.35]
                    if good_chunks:
                        rag_lines = ["\nHere are some relevant patterns and files retrieved from the existing codebase that you should align with:"]
                        for chunk in good_chunks:
                            f_path = chunk["file_path"]
                            try:
                                rel_path = Path(f_path).relative_to(indexer.workspace)
                                path_str = f"workspace://{rel_path.as_posix()}"
                            except Exception:
                                path_str = f_path
                            rag_lines.append(f"--- File: {path_str} ---")
                            rag_lines.append(chunk["content"])
                        rag_context = "\n".join(rag_lines) + "\n"
                        logger.info("Universal Coder: Injected %d codebase RAG chunks for guidance.", len(good_chunks))
            except Exception as e:
                logger.error("Universal Coder: Failed to fetch RAG context: %s", e)

        system_prompt = f"""You are JARVIS, an expert software engineering assistant.
Your task is to write complete, fully functional, and highly optimized source code in the "{language}" language.
Requirements:
1. Generate ONLY valid, executable source code.
2. DO NOT wrap the code in markdown blocks (like ```python ... ```).
3. Do NOT include any introductory or concluding text, explanations, or conversational filler.
4. Do NOT use code placeholders or "TODO" comments; the script must be production-ready.
{design_system_instructions}{rag_context}"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Write complete code for: {prompt}"}
        ]

        code = await self.llm.chat(messages, timeout=600.0, num_predict=2048)
        code = _clean_code(code)

        # Self-correction loop
        ok, err = _verify_code(code, language)
        if not ok:
            logger.warning("Code generation failed verification: %s. Retrying self-correction...", err)
            correction_prompt = f"""The previous code you generated had validation errors:
{err}

Please rewrite the complete code to fix this issue.
Generate ONLY valid, executable source code. Do not wrap the code in markdown blocks. Do not explain the fix.
"""
            # Copy messages list so we do not mutate history unexpectedly
            correction_messages = list(messages)
            correction_messages.append({"role": "assistant", "content": code})
            correction_messages.append({"role": "user", "content": correction_prompt})
            try:
                corrected_code = await self.llm.chat(correction_messages, timeout=600.0, num_predict=2048)
                corrected_code = _clean_code(corrected_code)
                ok2, err2 = _verify_code(corrected_code, language)
                if ok2:
                    code = corrected_code
                else:
                    logger.warning("Self-correction also failed verification: %s. Using first code.", err2)
            except Exception as e:
                logger.warning("Self-correction LLM call failed: %s", e)

        result = {
            "language": language,
            "code": code,
            "path": None,
            "size": len(code.encode("utf-8")),
        }

        if file_path:
            resolved_path = Path(file_path).expanduser().resolve()
            logger.info("Universal Coder writing output to %s", resolved_path)
            self.automation.create_file(str(resolved_path), code)
            result["path"] = str(resolved_path)

            try:
                from jarvis.services.sync_brain import BrainSyncService
                sync_service = BrainSyncService()
                asyncio.create_task(
                    sync_service.sync_memory_agent(
                        [str(resolved_path)],
                        task_description=f"Coder Agent write file for prompt: {prompt}"
                    )
                )
            except Exception as e:
                logger.warning("Failed to launch background brain sync: %s", e)

        return result
