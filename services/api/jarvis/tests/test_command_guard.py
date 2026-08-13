import pytest
import sys
from jarvis.services.automation import AutomationService
from jarvis.core.config import get_settings

@pytest.fixture
def automation_service():
    return AutomationService()

def test_command_guard_empty(automation_service):
    is_safe, reason = automation_service._is_command_safe([])
    assert is_safe is False
    assert "empty" in reason

def test_command_guard_blocked_utilities(automation_service):
    is_safe, reason = automation_service._is_command_safe(["format", "c:"])
    assert is_safe is False
    assert "blocked" in reason

    is_safe, reason = automation_service._is_command_safe(["shred", "-u", "file.txt"])
    assert is_safe is False
    assert "blocked" in reason

def test_command_guard_win32_del(automation_service):
    is_safe, reason = automation_service._is_command_safe(["del", "/s", "important_folder"])
    assert is_safe is False
    assert "recursive" in reason

    # Standard non-recursive deletions should pass
    is_safe, reason = automation_service._is_command_safe(["del", "temp_file.txt"])
    assert is_safe is True

def test_command_guard_recursive_root_deletions(automation_service):
    is_safe, reason = automation_service._is_command_safe(["rm", "-rf", "/"])
    assert is_safe is False
    assert "root" in reason

    is_safe, reason = automation_service._is_command_safe(["rm", "-r", "c:/"])
    assert is_safe is False
    assert "root" in reason

def test_command_guard_chaining_injection(automation_service):
    is_safe, reason = automation_service._is_command_safe(["pytest", "arg1; rm -rf /"])
    assert is_safe is False
    assert "chaining" in reason

    is_safe, reason = automation_service._is_command_safe(["npm", "run && format"])
    assert is_safe is False
    assert "chaining" in reason

def test_command_guard_whitelisted_commands(automation_service):
    is_safe, reason = automation_service._is_command_safe([sys.executable, "-m", "pytest"])
    assert is_safe is True
    assert reason == "Safe"

    is_safe, reason = automation_service._is_command_safe(["npm", "test"])
    assert is_safe is True
    assert reason == "Safe"

@pytest.mark.asyncio
async def test_command_guard_execution_interception(automation_service, tmp_path):
    settings = get_settings()
    original_val = settings.enable_command_guard
    settings.enable_command_guard = True
    try:
        # Construct blocked command execution
        cmd = ["format", "d:"]
        result = await automation_service._execute_async_cli_command(cmd, str(tmp_path))
        
        assert result["return_code"] == -1
        assert "blocked by Command Guard" in result["stderr"]
        assert result["stdout"] == ""
    finally:
        settings.enable_command_guard = original_val
