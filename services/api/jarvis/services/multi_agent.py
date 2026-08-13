"""Multi-Agent Automation & Autopilot Service."""

import logging
import sys
import re
import py_compile
import tempfile
import asyncio
from pathlib import Path
from typing import Dict, List, Tuple, Any

from jarvis.services.llm import LLMService
from jarvis.services.automation import AutomationService, _parse_project_files, _verify_project_files
from jarvis.core.exceptions import ValidationError

logger = logging.getLogger("jarvis.services.multi_agent")


class MultiAgentService:
    def __init__(self, workspace_path: str = "d:\\jarvis") -> None:
        self.workspace = Path(workspace_path).expanduser().resolve()
        self.llm = LLMService()
        self.automation = AutomationService()

    def resolve_target_path(self, rel_path: str) -> Path:
        """Resolve target path safely, handling Linux-like home/Downloads paths on Windows."""
        # Standardize to use forward slashes for matching
        norm_path = rel_path.replace("\\", "/")
        
        # Check if it looks like a Windows absolute path (e.g. C:\... or c:/...)
        if re.match(r'^[a-zA-Z]:', norm_path):
            return Path(norm_path)
            
        # Check for home directory indicators
        if norm_path.startswith("~/"):
            return Path.home() / norm_path[2:]
        
        # Check for typical linux/mac home paths
        if norm_path.startswith("/home/user/") or norm_path.startswith("/Users/user/"):
            parts = norm_path.strip("/").split("/")
            if len(parts) > 2:
                return Path.home() / "/".join(parts[2:])
            return Path.home()
            
        if norm_path.startswith("/home/") or norm_path.startswith("/Users/"):
            parts = norm_path.strip("/").split("/")
            if len(parts) > 2:
                return Path.home() / "/".join(parts[2:])
            return Path.home()

        # If it starts with downloads/ or downloads\ (case-insensitive) or has it as first segment
        lower_path = norm_path.lower()
        if lower_path.startswith("downloads/") or lower_path.startswith("/downloads/"):
            stripped = norm_path.lstrip("/")
            parts = stripped.split("/")
            if len(parts) > 1:
                return Path.home() / "Downloads" / "/".join(parts[1:])
            return Path.home() / "Downloads"

        # Fallback to standard workspace joining
        return self.workspace / norm_path.lstrip("/")

    async def run_autopilot(self, task_description: str) -> dict:
        """
        Execute the multi-agent coordination loop:
        Architect -> [Developer -> Reviewer -> QA/CLI (Self-Healing Loop)] -> Memory
        """
        logger.info("Starting autopilot loop for task: %s", task_description)
        logs = ["[AUTOPILOT] Starting multi-agent pipeline..."]
        
        # Ensure brain directory exists
        brain_dir = self.workspace / "brain"
        brain_dir.mkdir(parents=True, exist_ok=True)

        # ----------------------------------------------------
        # 1. ARCHITECT PHASE
        # ----------------------------------------------------
        logs.append("[ARCHITECT] Analyzing requirements and context...")
        
        # Read Project Brain context
        master_mem = self._read_brain_file("master-memory.md")
        arch = self._read_brain_file("architecture.md")
        decisions = self._read_brain_file("decisions.md")
        
        architect_prompt = f"""You are the Architect Agent for JARVIS, in charge of system design and plans.
Analyze this task: {task_description}

Read the project context:
--- MASTER MEMORY ---
{master_mem}
--- ARCHITECTURE ---
{arch}
--- DECISIONS ---
{decisions}

Generate a detailed, step-by-step implementation plan for this task.
Include files to modify/create and specific validation steps.
Output ONLY the markdown content of the plan. Do not wrap the response in markdown blocks (```) or include conversational introductory/concluding text.
"""
        impl_plan = await self.llm.chat([{"role": "user", "content": architect_prompt}], timeout=300.0)
        impl_plan = impl_plan.strip()
        
        # Save implementation_plan.md to workspace
        plan_path = self.workspace / "implementation_plan.md"
        plan_path.write_text(impl_plan, encoding="utf-8")
        logs.append(f"[ARCHITECT] Created implementation plan at {plan_path.name}")

        # ----------------------------------------------------
        # 2. COORDINATED FEEDBACK LOOP (Developer -> Reviewer -> QA/CLI)
        # ----------------------------------------------------
        patterns = self._read_brain_file("patterns.md")
        mistakes = self._read_brain_file("mistakes.md")
        
        developer_prompt = f"""You are the Developer Agent for JARVIS. Your task is to implement the changes specified in the implementation plan.
Task: {task_description}
Plan: {impl_plan}
Coding patterns: {patterns}
Past mistakes to avoid: {mistakes}

Output the complete file contents for each file you create or modify. You MUST use the standard custom separator tags:

--- FILE: path/to/file.ext ---
[full code content of the file]
--- END FILE ---

Ensure all code is production-ready, complete, and contains no placeholders.
Output ONLY the file blocks. Do not add conversational text or wrap the response in markdown blocks.
"""
        
        max_loops = 3
        loop_index = 0
        success = False
        feedback_context = ""
        written_files = []
        implemented_changes_text = ""
        review_report = ""
        qa_report = ""
        
        # Keep track of conversation history for the developer
        dev_messages = [{"role": "user", "content": developer_prompt}]
        
        while loop_index < max_loops:
            loop_index += 1
            logs.append(f"[LOOP] Starting coordination loop {loop_index}/{max_loops}...")
            
            # Developer implementation
            if loop_index == 1:
                dev_response = await self.llm.chat(dev_messages, timeout=600.0, num_predict=8192)
            else:
                logs.append(f"[DEVELOPER] Retrying with feedback context in loop {loop_index}...")
                retry_messages = dev_messages.copy()
                retry_messages.append({"role": "assistant", "content": dev_response})
                retry_messages.append({"role": "user", "content": f"The changes failed verification. Please fix the following issues:\n\n{feedback_context}"})
                dev_response = await self.llm.chat(retry_messages, timeout=600.0, num_predict=8192)
            
            parsed_files = _parse_project_files(dev_response)
            if not parsed_files:
                feedback_context = "Could not parse any files from Developer output. Ensure files are wrapped in --- FILE: path --- and --- END FILE ---."
                logs.append(f"[DEVELOPER] Failed to parse files in loop {loop_index}.")
                continue
                
            # Quick syntax validation
            ok, syntax_err = _verify_project_files(parsed_files)
            if not ok:
                feedback_context = f"Syntax compilation check failed:\n{syntax_err}"
                logs.append(f"[DEVELOPER] Syntax check failed in loop {loop_index}: {syntax_err}")
                continue
            
            # Write files to target destination
            written_files = []
            implemented_changes_text = ""
            for rel_path, content in parsed_files.items():
                target = self.resolve_target_path(rel_path)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
                
                try:
                    display_path = str(target.relative_to(self.workspace))
                except ValueError:
                    display_path = str(target)
                
                written_files.append(display_path)
                logs.append(f"[DEVELOPER] Wrote file: {display_path}")
                implemented_changes_text += f"\n--- FILE: {display_path} ---\n{content}\n"

            # Determine the best directory for running CLI validation (find config parent of first written file)
            project_dir = self.workspace
            if written_files:
                first_written_path = self.workspace / written_files[0]
                curr = first_written_path.parent
                while curr != self.workspace and curr != curr.parent:
                    if (curr / "package.json").exists() or (curr / "pyproject.toml").exists() or (curr / "requirements.txt").exists():
                        project_dir = curr
                        break
                    curr = curr.parent

            # Reviewer audit
            logs.append("[REVIEWER] Inspecting changes for compliance and styling...")
            reviewer_prompt = f"""You are the Reviewer Agent for JARVIS, auditing code quality, cleanliness, security, and architectural compliance.
Analyze the task: {task_description}
And the changes that were just implemented:
{implemented_changes_text}
Approved patterns: {patterns}

Provide a detailed code review report. List any bugs, styling deviations, security risks, or improvements.
At the very top of your response, on the first line, you MUST write either:
Status: APPROVED
or
Status: REJECTED

Followed by your detailed markdown report. Output ONLY the status and the markdown content. Do not wrap the response in markdown blocks (```) or include conversational introductory/concluding text.
"""
            review_report = await self.llm.chat([{"role": "user", "content": reviewer_prompt}], timeout=300.0)
            review_report = review_report.strip()
            
            # Save review_report.md
            review_path = self.workspace / "review_report.md"
            review_path.write_text(review_report, encoding="utf-8")
            logs.append(f"[REVIEWER] Created review report at {review_path.name}")
            
            first_line = review_report.splitlines()[0] if review_report else ""
            reviewer_approved = "APPROVED" in first_line.upper()

            # QA CLI validation
            logs.append(f"[QA] Running automated CLI validation in {project_dir}...")
            validation_res = await self.automation.run_project_validation(str(project_dir))
            qa_success = validation_res["success"]

            # Save qa_report.md
            qa_report_lines = [
                "# QA CLI Validation Report",
                f"**Status**: {'PASS' if qa_success else 'FAIL'}",
                f"**Environment**: {validation_res['environment']}",
                "",
                "## Validation Commands Logged:"
            ]
            for res in validation_res.get("validation_results", []):
                qa_report_lines.append(f"### Command: `{res['command']}` (Exit Code: {res['return_code']})")
                if res["parsed_errors"]:
                    qa_report_lines.append("#### Errors:")
                    for err in res["parsed_errors"]:
                        qa_report_lines.append(f"- `{err['file']}:{err['line']}`: {err['message']} ({err['severity']})")
                if res["parsed_warnings"]:
                    qa_report_lines.append("#### Warnings:")
                    for warn in res["parsed_warnings"]:
                        qa_report_lines.append(f"- `{warn['file']}:{warn['line']}`: {warn['message']} ({warn['severity']})")
                if not res["parsed_errors"] and not res["parsed_warnings"]:
                    qa_report_lines.append("- No errors or warnings parsed.")
                qa_report_lines.append("")

            qa_report = "\n".join(qa_report_lines)
            qa_path = self.workspace / "qa_report.md"
            qa_path.write_text(qa_report, encoding="utf-8")
            logs.append(f"[QA] Created QA report at {qa_path.name}")

            # Check termination condition
            if reviewer_approved and qa_success:
                success = True
                logs.append(f"[LOOP] All checks passed successfully on loop {loop_index}.")
                break
            else:
                feedback_parts = []
                if not reviewer_approved:
                    feedback_parts.append(f"### Reviewer Feedback (Status: REJECTED):\n{review_report}")
                if not qa_success:
                    feedback_parts.append("### QA CLI Validation Errors:")
                    for res in validation_res.get("validation_results", []):
                        for err in res["parsed_errors"]:
                            feedback_parts.append(f"- ERROR in {err['file']}:{err['line']}: {err['message']} (Command: {res['command']})")
                
                feedback_context = "\n\n".join(feedback_parts)
                logs.append(f"[LOOP] Self-healing needed. Reviewer approved={reviewer_approved}, QA success={qa_success}.")

        if not success:
            logs.append(f"[AUTOPILOT] Coordination loop finished after {loop_index} iterations without full success.")
        
        # ----------------------------------------------------
        # 3. MEMORY PHASE
        # ----------------------------------------------------
        logs.append("[MEMORY] Harvesting updates for Project Brain...")
        try:
            from jarvis.services.sync_brain import BrainSyncService
            sync_service = BrainSyncService()
            sync_res = await sync_service.sync_memory_agent(
                written_files,
                task_description=f"Autopilot Task: {task_description}"
            )
            for f in sync_res.get("updated_files", []):
                logs.append(f"[MEMORY] Updated brain context file: {f}")
            if not sync_res.get("updated_files"):
                logs.append("[MEMORY] No changes to memory files needed.")
        except Exception as e:
            logger.exception("Failed to run Memory Agent phase")
            logs.append(f"[MEMORY] Error during sync: {e}")

        logs.append("[AUTOPILOT] Loop completed successfully.")
        return {
            "success": success,
            "log": logs,
            "plan_path": str(plan_path),
            "review_path": str(review_path),
            "qa_path": str(qa_path),
            "files_modified": written_files,
        }

    def _read_brain_file(self, filename: str) -> str:
        path = self.workspace / "brain" / filename
        if path.exists() and path.is_file():
            try:
                return path.read_text(encoding="utf-8", errors="replace")
            except Exception as e:
                logger.warning("Failed to read brain file %s: %s", filename, e)
        return f"(File {filename} is empty or not created yet.)"
