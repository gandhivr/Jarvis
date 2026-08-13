import sys
import os
import io
import time
import contextlib
import subprocess
import platform
import psutil
from typing import Annotated
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from jarvis.services.system_monitor import SystemMonitorService
from jarvis.services.orchestrator import ConversationOrchestrator
from jarvis.db.session import get_db

router = APIRouter()
monitor = SystemMonitorService()
orchestrator = ConversationOrchestrator()


class KillProcessRequest(BaseModel):
    pid: int


class TerminalRequest(BaseModel):
    command: str
    conversation_id: str | None = None


@router.get("/system/metrics")
async def metrics():
    return monitor.get_metrics()


@router.post("/system/processes/kill")
async def kill_process(body: KillProcessRequest):
    try:
        pid = body.pid
        if pid == os.getpid():
            raise HTTPException(status_code=400, detail="Cannot kill own JARVIS API process")
        
        proc = psutil.Process(pid)
        proc.terminate()
        return {"ok": True, "message": f"Process {pid} terminated successfully"}
    except psutil.NoSuchProcess:
        raise HTTPException(status_code=404, detail=f"Process {body.pid} not found")
    except psutil.AccessDenied:
        raise HTTPException(status_code=403, detail=f"Access denied to terminate process {body.pid}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/system/terminal")
async def terminal_command(
    body: TerminalRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    command = body.command.strip()
    if not command:
        return {"output": []}

    lower_cmd = command.lower()

    # 1. Help Menu
    if lower_cmd == "help":
        return {
            "output": [
                {"text": "JARVIS CONSOLE TERMINAL HELP MENU", "type": "header"},
                {"text": "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", "type": "divider"},
                {"text": "shell <cmd>  Execute system shell/PowerShell command (e.g., shell dir)", "type": "system"},
                {"text": "$ <cmd>      Shortcut for shell command (e.g., $ ipconfig)", "type": "system"},
                {"text": "py <expr>    Evaluate or run Python code (e.g., py 100 * 2.5)", "type": "system"},
                {"text": "sysinfo      Retrieve real-time hardware architecture briefing", "type": "system"},
                {"text": "clear        Clears the terminal scroll log list", "type": "system"},
                {"text": "<any text>   Default chat route to assistant query", "type": "system"},
            ]
        }

    # 2. Sysinfo dynamic briefing
    if lower_cmd == "sysinfo":
        try:
            uptime = int(time.time() - psutil.boot_time()) if hasattr(time, "time") else 0
            uptime_hours = uptime // 3600
            uptime_mins = (uptime % 3600) // 60
            
            return {
                "output": [
                    {"text": "SYSTEM BRIEFING ARCHITECTURE", "type": "briefing"},
                    {"text": "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━", "type": "divider"},
                    {"text": f"OS Platform:  {platform.system()} {platform.release()} ({platform.architecture()[0]})", "type": "info"},
                    {"text": f"Processor:    {platform.processor()}", "type": "info"},
                    {"text": f"CPU Cores:    {psutil.cpu_count(logical=False)} Physical, {psutil.cpu_count(logical=True)} Logical", "type": "info"},
                    {"text": f"Memory RAM:   {round(psutil.virtual_memory().total / (1024**3), 2)} GB", "type": "info"},
                    {"text": f"System Uptime: {uptime_hours}h {uptime_mins}m", "type": "info"},
                    {"text": "Mainframe secure status check: 100% OK", "type": "success"},
                ]
            }
        except Exception as e:
            return {"output": [{"text": f"Failed to retrieve sysinfo: {e}", "type": "error"}]}

    # 3. Shell subprocess executions
    if command.startswith("shell ") or command.startswith("$ "):
        cmd_str = command[6:] if command.startswith("shell ") else command[2:]
        try:
            # Check manual console input safety with Command Guard
            from jarvis.services.automation import AutomationService
            auto_service = AutomationService()
            if auto_service.settings.enable_command_guard:
                is_safe, reason = auto_service._is_command_safe(cmd_str.split())
                if not is_safe:
                    return {"output": [{"text": f"Error: Command blocked by Command Guard. Reason: {reason}", "type": "error"}]}

            res = subprocess.run(
                cmd_str,
                shell=True,
                capture_output=True,
                text=True,
                timeout=10,
            )
            output = []
            if res.stdout:
                for line in res.stdout.splitlines():
                    if line.strip():
                        output.append({"text": line, "type": "info"})
            if res.stderr:
                for line in res.stderr.splitlines():
                    if line.strip():
                        output.append({"text": line, "type": "error"})
            if not output:
                output = [{"text": f"Command returned exit code {res.returncode}", "type": "success"}]
            return {"output": output}
        except subprocess.TimeoutExpired:
            return {"output": [{"text": "Execution timeout (10s limit exceeded)", "type": "error"}]}
        except Exception as e:
            return {"output": [{"text": f"Execution failed: {e}", "type": "error"}]}

    # 4. Python scripting evaluation
    if command.startswith("py ") or command.startswith("python ") or command.startswith(">>> "):
        script = command[3:] if command.startswith("py ") else (command[7:] if command.startswith("python ") else command[4:])
        try:
            # Try plain expression evaluation
            result_val = eval(script, {}, {})
            return {"output": [{"text": str(result_val), "type": "success"}]}
        except SyntaxError:
            # Try multi-line statement execution
            try:
                f = io.StringIO()
                with contextlib.redirect_stdout(f):
                    exec(script, {}, {})
                output_str = f.getvalue().strip()
                return {"output": [{"text": output_str if output_str else "Statement executed.", "type": "success"}]}
            except Exception as ex:
                return {"output": [{"text": f"Runtime Error: {ex}", "type": "error"}]}
        except Exception as ex:
            return {"output": [{"text": f"Syntax Error: {ex}", "type": "error"}]}

    # 5. Default natural language AI chat execution
    try:
        res = await orchestrator.chat(
            session=db,
            user_message=command,
            conversation_id=body.conversation_id,
            use_tools=True,
        )
        content = res.get("content", "")
        # Remove any leading/trailing blank lines
        lines = [line for line in content.splitlines() if line.strip()]
        output = []
        for line in lines:
            output.append({"text": line, "type": "ai-speak"})
        return {
            "output": output,
            "conversation_id": res.get("conversation_id"),
        }
    except Exception as e:
        return {"output": [{"text": f"AI response failed: {e}", "type": "error"}]}
