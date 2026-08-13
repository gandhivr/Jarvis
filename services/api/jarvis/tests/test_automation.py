import pytest
import asyncio
import os
import shutil
import sys
from pathlib import Path
from jarvis.services.automation import AutomationService

@pytest.fixture
def automation_service():
    return AutomationService()

@pytest.fixture
def temp_project_dir(tmp_path):
    # Set up a temporary directory structure for testing
    project_dir = tmp_path / "test_project"
    project_dir.mkdir()
    return project_dir

@pytest.mark.asyncio
async def test_detect_project_environment(automation_service, temp_project_dir):
    # Test Node.js detection
    (temp_project_dir / "package.json").write_text("{}", encoding="utf-8")
    env = await automation_service._detect_project_environment(str(temp_project_dir))
    assert env == 'nodejs'

    # Clean up package.json and test Python detection
    (temp_project_dir / "package.json").unlink()
    (temp_project_dir / "requirements.txt").touch()
    env = await automation_service._detect_project_environment(str(temp_project_dir))
    assert env == 'python'

    # Clean up requirements.txt and test general detection
    (temp_project_dir / "requirements.txt").unlink()
    env = await automation_service._detect_project_environment(str(temp_project_dir))
    assert env == 'general'

    # Test non-existent path
    env = await automation_service._detect_project_environment(str(temp_project_dir / "nonexistent"))
    assert env == 'unknown'

@pytest.mark.asyncio
async def test_execute_async_cli_command_success(automation_service, temp_project_dir):
    # Run a simple python print command
    cmd = [sys.executable, "-c", "print('hello from automation test')"]
    result = await automation_service._execute_async_cli_command(cmd, str(temp_project_dir))
    
    assert result["return_code"] == 0
    assert "hello from automation test" in result["stdout"]
    assert result["stderr"] == ""

@pytest.mark.asyncio
async def test_execute_async_cli_command_failure(automation_service, temp_project_dir):
    # Run a failing python command
    cmd = [sys.executable, "-c", "import sys; print('failure on stderr', file=sys.stderr); sys.exit(42)"]
    result = await automation_service._execute_async_cli_command(cmd, str(temp_project_dir))
    
    assert result["return_code"] == 42 or (sys.platform == "win32" and result["return_code"] != 0)
    assert result["stdout"] == ""
    assert "failure on stderr" in result["stderr"]

@pytest.mark.asyncio
async def test_execute_async_cli_command_timeout(automation_service, temp_project_dir):
    # Run a command that takes too long
    cmd = [sys.executable, "-c", "import time; time.sleep(10)"]
    result = await automation_service._execute_async_cli_command(cmd, str(temp_project_dir), timeout=1)
    
    assert result["return_code"] == 124
    assert "timed out" in result["stderr"]

def test_parse_cli_output(automation_service):
    # Mock some standard compiler/linter error lines
    sample_output = (
        "my_file.py:12: error: Syntax error here\n"
        "another_file.js:25:30: warning: Unused variable 'x'\n"
        "some_file.py:5: note: some extra info\n"
        "Traceback (most recent call last):\n"
        "  File \"my_file.py\", line 10, in <module>\n"
        "ValueError: invalid value\n"
    )
    
    parsed = automation_service._parse_cli_output(sample_output)
    
    # Assert standard error parsing
    assert any(p["file"] == "my_file.py" and p["line"] == 12 and "Syntax error" in p["message"] and p["severity"] == "error" for p in parsed)
    assert any(p["file"] == "another_file.js" and p["line"] == 25 and "Unused variable" in p["message"] and p["severity"] == "warning" for p in parsed)
    
    # Assert fallback matching for exceptions/tracebacks
    assert any(p["file"] == "general_cli_output" and "ValueError" in p["message"] for p in parsed)

@pytest.mark.asyncio
async def test_run_project_validation_empty(automation_service, temp_project_dir):
    # Test run validation on a general directory where no command runs
    res = await automation_service.run_project_validation(str(temp_project_dir))
    assert res["success"] is True
    assert res["environment"] == "general"
    assert res["validation_results"] == []
