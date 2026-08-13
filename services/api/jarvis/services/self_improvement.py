"""J.A.R.V.I.S. Self-Improvement Agent Service."""

import logging
import os
import shutil
import subprocess
import py_compile
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from jarvis.services.llm import LLMService
from jarvis.services.diff_util import generate_diff

logger = logging.getLogger("jarvis.services.self_improvement")

# Default ignore directories to keep the scan safe and fast
IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    ".vscode",
    "dist",
    "target",
    "src-tauri/target",
    "__pycache__",
    ".agent",
    "artifacts",
}

# Supported file extensions
SUPPORTED_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx"}


class SelfImprovementService:
    def __init__(self, workspace_path: str = "d:\\jarvis") -> None:
        self.workspace = Path(workspace_path).resolve()
        self.llm = LLMService()

    def get_candidate_files(self) -> List[Dict[str, Any]]:
        """Scan workspace and find files suitable for self-improvement."""
        candidates = []
        if not self.workspace.exists():
            logger.warning("Workspace path %s does not exist", self.workspace)
            return candidates

        for root, dirs, files in os.walk(self.workspace):
            # Prune ignored directories in-place
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".")]

            for file in files:
                ext = Path(file).suffix.lower()
                if ext in SUPPORTED_EXTS:
                    full_path = Path(root) / file
                    # Skip backup files
                    if file.endswith(".bak"):
                        continue
                    
                    try:
                        size = full_path.stat().st_size
                        rel_path = full_path.relative_to(self.workspace)
                        
                        # Count lines
                        with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                            lines = f.readlines()
                            line_count = len(lines)

                        candidates.append({
                            "name": file,
                            "path": str(rel_path).replace("\\", "/"),
                            "absolute_path": str(full_path),
                            "extension": ext,
                            "size_bytes": size,
                            "line_count": line_count,
                        })
                    except Exception as e:
                        logger.error("Failed to read metrics for %s: %s", full_path, e)

        # Sort by relative path alphabetically
        candidates.sort(key=lambda x: x["path"])
        return candidates

    async def generate_suggestions(self, rel_path: str) -> Dict[str, Any]:
        """Analyze a file and suggest optimizations using LLM."""
        abs_path = self.workspace / rel_path
        if not abs_path.exists() or not abs_path.is_file():
            raise FileNotFoundError(f"File not found: {rel_path}")

        ext = abs_path.suffix.lower()
        
        with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
            code_content = f.read()

        system_prompt = (
            "You are JARVIS, an advanced codebase review agent. Analyze the provided file and "
            "recommend three concrete, specific code quality improvements or optimizations.\n"
            "You MUST return your response as a valid JSON object with the following fields:\n"
            "{\n"
            "  \"complexity\": \"Low\" | \"Medium\" | \"High\",\n"
            "  \"bugs\": <estimated potential bug count as integer>,\n"
            "  \"smells\": <estimated code smell count as integer>,\n"
            "  \"suggestions\": \"<three recommendations as formatted text/markdown, keep explanations short and precise>\"\n"
            "}\n"
            "Ensure the output is ONLY valid JSON. Do not wrap the JSON in markdown code blocks."
        )

        user_content = f"Analyze the following code from file '{rel_path}':\n\n{code_content}"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]

        logger.info("Generating optimization suggestions for %s", rel_path)
        raw_response = await self.llm.chat(messages, timeout=600.0)

        # Parse JSON
        complexity = "Low"
        bugs = 0
        smells = 0
        suggestions = raw_response

        cleaned_json = raw_response.strip()
        if cleaned_json.startswith("```"):
            lines = cleaned_json.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned_json = "\n".join(lines).strip()

        try:
            parsed = json.loads(cleaned_json)
            complexity = parsed.get("complexity", "Low")
            bugs = int(parsed.get("bugs", 0))
            smells = int(parsed.get("smells", 0))
            suggestions = parsed.get("suggestions", raw_response)
        except Exception:
            logger.warning("Failed to parse JSON response from LLM for code metrics. Raw: %s", raw_response)

        return {
            "file_path": rel_path,
            "suggestions": suggestions,
            "original_code": code_content,
            "language": "python" if ext == ".py" else "typescript",
            "metrics": {
                "complexity": complexity,
                "bugs": bugs,
                "smells": smells
            }
        }

    def _verify_python_syntax(self, filepath: Path) -> Tuple[bool, str]:
        """Run compilation check on a python file."""
        try:
            py_compile.compile(str(filepath), doraise=True)
            return True, "Python compilation successful."
        except py_compile.PyCompileError as e:
            return False, f"Syntax Error: {e.msg}"
        except Exception as e:
            return False, f"Verification failed: {e}"

    def _verify_typescript_syntax(self, filepath: Path) -> Tuple[bool, str]:
        """Run TypeScript tsc syntax check in the desktop directory."""
        desktop_dir = self.workspace / "apps" / "desktop"
        if not desktop_dir.exists():
            return True, "No apps/desktop directory found to run TypeScript check."

        # Run tsc check using npx
        try:
            # We check the specific file or check whole project noEmit
            # Checking noEmit is safest but can be slow. Let's do npx tsc --noEmit
            logger.info("Running TypeScript check via tsc...")
            res = subprocess.run(
                "npx tsc --noEmit",
                shell=True,
                cwd=str(desktop_dir),
                capture_output=True,
                text=True,
                timeout=45,
            )
            if res.returncode == 0:
                return True, "TypeScript compilation successful."
            else:
                # Capture stderr or stdout
                err_msg = res.stdout or res.stderr
                # Return first 5 lines of error for clarity
                lines = err_msg.splitlines()[:8]
                return False, "TypeScript compilation error:\n" + "\n".join(lines)
        except subprocess.TimeoutExpired:
            return False, "TypeScript compilation timed out after 45 seconds."
        except Exception as e:
            return False, f"TypeScript check engine failed: {e}"

    async def apply_refactor(
        self, 
        rel_path: str, 
        instruction: str,
        dry_run: bool = True
    ) -> Dict[str, Any]:
        """Safely edit, compile check, and either commit or generate dry-run preview."""
        abs_path = (self.workspace / rel_path).resolve()
        if not abs_path.exists() or not abs_path.is_file():
            raise FileNotFoundError(f"File not found: {rel_path}")

        # Ensure path is within the workspace directory (security guard)
        if not str(abs_path).startswith(str(self.workspace)):
            raise PermissionError("Access denied: File is outside workspace boundaries.")

        # Read original code
        with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
            original_code = f.read()

        # Step 1: Query LLM for refactoring
        ext = abs_path.suffix.lower()
        system_prompt = (
            "You are JARVIS, a highly safe self-improvement refactoring agent.\n"
            f"Your task is to refactor, optimize, or resolve issues in the following {ext} source code file.\n"
            f"Instruction: {instruction}\n"
            "Requirements:\n"
            "1. Output ONLY the raw, complete source code. Do NOT wrap the response in markdown blocks (```).\n"
            "2. Do NOT add any explanations, introductory text, or conversational lines.\n"
            "3. Ensure the file is complete and does not contain TODO comments or placeholders."
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Here is the code of '{rel_path}':\n\n{original_code}"}
        ]

        log_steps = ["[LLM] Sending refactoring request to LLM service..."]
        try:
            refactored_code = await self.llm.chat(messages, timeout=600.0, num_predict=4096)
            
            # Clean up markdown fences if LLM ignored instructions
            refactored_code = refactored_code.strip()
            if refactored_code.startswith("```"):
                lines = refactored_code.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                refactored_code = "\n".join(lines).strip()

            log_steps.append("[LLM] Refactoring code received from LLM.")
        except Exception as e:
            return {
                "ok": False,
                "error": f"LLM refactoring failed: {e}",
                "log": log_steps
            }

        if not refactored_code or len(refactored_code) < 10:
            return {
                "ok": False,
                "error": "LLM returned empty or too-short code block.",
                "log": log_steps
            }

        # Generate Diff preview
        diff_preview = generate_diff(original_code, refactored_code, filename=abs_path.name)

        if dry_run:
            log_steps.append("[DRY-RUN] Code optimization completed. Preview diff generated.")
            return {
                "ok": True,
                "refactored_code": refactored_code,
                "diff_preview": diff_preview,
                "message": "Proposed refactoring generated successfully.",
                "log": log_steps
            }

        # If not dry-run, proceed directly to commit code changes
        return await self.commit_refactor(rel_path, refactored_code)

    async def commit_refactor(
        self,
        rel_path: str,
        refactored_code: str
    ) -> Dict[str, Any]:
        """Overwrite target file, compile/verify, and either commit or restore backup."""
        abs_path = (self.workspace / rel_path).resolve()
        if not abs_path.exists() or not abs_path.is_file():
            raise FileNotFoundError(f"File not found: {rel_path}")

        # Ensure path is within the workspace directory (security guard)
        if not str(abs_path).startswith(str(self.workspace)):
            raise PermissionError("Access denied: File is outside workspace boundaries.")

        # Read original code
        with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
            original_code = f.read()

        # Step 1: Create Backup file
        backup_path = abs_path.with_suffix(abs_path.suffix + ".bak")
        shutil.copy2(abs_path, backup_path)
        log_steps = [f"[BACKUP] Created backup file at {backup_path.name}"]

        # Step 2: Write refactored code to file
        log_steps.append(f"[WRITE] Overwriting target file {abs_path.name}")
        with open(abs_path, "w", encoding="utf-8") as f:
            f.write(refactored_code)

        # Step 3: Run Compilation/Lint verification checks
        log_steps.append("[VERIFY] Starting syntax and compilation validation...")
        ext = abs_path.suffix.lower()
        ok = False
        verify_msg = ""
        if ext == ".py":
            ok, verify_msg = self._verify_python_syntax(abs_path)
        elif ext in {".ts", ".tsx"}:
            ok, verify_msg = self._verify_typescript_syntax(abs_path)
        else:
            # Fallback success for simple static files
            ok, verify_msg = True, "Static file check skipped."

        log_steps.append(f"[VERIFY] Result: {verify_msg}")

        # Step 4: Commit or Rollback
        if ok:
            log_steps.append("[COMMIT] Code verified successfully. Deleting backup file.")
            try:
                if backup_path.exists():
                    backup_path.unlink()
            except Exception as e:
                logger.warning("Could not delete backup file: %s", e)
            return {
                "ok": True,
                "message": "Refactoring successfully verified and committed.",
                "log": log_steps,
                "diff_preview": f"Successfully updated {rel_path}"
            }
        else:
            log_steps.append("[ROLLBACK] Verification failed! Restoring original file contents.")
            try:
                if backup_path.exists():
                    shutil.copy2(backup_path, abs_path)
                    backup_path.unlink()
            except Exception as e:
                logger.critical("ROLLBACK CRITICAL FAILURE: Could not restore from backup! %s", e)
            return {
                "ok": False,
                "error": f"Refactoring compilation failed: {verify_msg}",
                "log": log_steps
            }
