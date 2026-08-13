import pytest
import os
import shutil
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from jarvis.services.watcher import WorkspaceWatcherService

@pytest.fixture
def temp_workspace(tmp_path):
    # Set up basic workspace structure
    (tmp_path / "brain").mkdir(exist_ok=True)
    (tmp_path / "brain" / "master-memory.md").write_text("info", encoding="utf-8")
    (tmp_path / "brain" / "memory.md").write_text("info", encoding="utf-8")
    (tmp_path / "brain" / "patterns.md").write_text("info", encoding="utf-8")
    (tmp_path / "brain" / "decisions.md").write_text("info", encoding="utf-8")
    (tmp_path / "brain" / "mistakes.md").write_text("info", encoding="utf-8")
    return tmp_path

@pytest.fixture
def watcher_service(temp_workspace):
    service = WorkspaceWatcherService(workspace_path=str(temp_workspace))
    return service

def test_scan_workspace_ignores_directories(watcher_service, temp_workspace):
    # 1. Valid python file in root
    file1 = temp_workspace / "valid.py"
    file1.write_text("print('hello')", encoding="utf-8")

    # 2. Python files in excluded directories
    git_dir = temp_workspace / ".git"
    git_dir.mkdir(exist_ok=True)
    (git_dir / "ignored.py").write_text("print('git')", encoding="utf-8")

    venv_dir = temp_workspace / ".venv"
    venv_dir.mkdir(exist_ok=True)
    (venv_dir / "ignored_venv.py").write_text("print('venv')", encoding="utf-8")

    brain_dir = temp_workspace / "brain"
    (brain_dir / "ignored_brain.py").write_text("print('brain')", encoding="utf-8")

    # Run initial baseline scan
    watcher_service._scan_workspace(init=True)
    assert str(file1) in watcher_service._files_state
    
    # Assert excluded paths are not monitored
    assert str(git_dir / "ignored.py") not in watcher_service._files_state
    assert str(venv_dir / "ignored_venv.py") not in watcher_service._files_state
    assert str(brain_dir / "ignored_brain.py") not in watcher_service._files_state

@pytest.mark.asyncio
@patch('jarvis.services.sync_brain.BrainSyncService.sync_memory_agent', new_callable=AsyncMock)
async def test_handle_modified_file_success(mock_sync, watcher_service, temp_workspace):
    file1 = temp_workspace / "valid.py"
    file1.write_text("print('hello')", encoding="utf-8")

    # Baseline scan
    watcher_service._scan_workspace(init=True)
    
    # Simulate saving valid code
    await watcher_service._handle_modified_file(str(file1))
    
    # Assert sync was triggered for valid file
    mock_sync.assert_called_once_with([str(file1)], task_description="Watcher updated: valid.py")

@pytest.mark.asyncio
@patch('jarvis.services.llm.LLMService.chat', new_callable=AsyncMock)
@patch('jarvis.services.sync_brain.BrainSyncService.sync_memory_agent', new_callable=AsyncMock)
async def test_handle_modified_file_healing_loop(mock_sync, mock_llm_chat, watcher_service, temp_workspace):
    # Create invalid python code (missing close parenthesis)
    file1 = temp_workspace / "invalid.py"
    file1.write_text("print('missing paren", encoding="utf-8")

    # Baseline scan
    watcher_service._scan_workspace(init=True)
    mtime = file1.stat().st_mtime
    watcher_service._files_state[str(file1)] = mtime

    # Mock LLM to return invalid code (so healing fails validation)
    mock_llm_chat.return_value = "print('still invalid"

    # Run modified file handler (should trigger healing, but fail verification)
    await watcher_service._handle_modified_file(str(file1))

    # Assert LLM was called once to attempt healing
    assert mock_llm_chat.call_count == 1
    # File content remains invalid (untouched on disk because verified check failed)
    assert file1.read_text(encoding="utf-8") == "print('missing paren"

    # Reset mock and try again with the same file state
    mock_llm_chat.reset_mock()
    await watcher_service._handle_modified_file(str(file1))
    
    # Assert LLM was not called this time (prevent infinite loop)
    mock_llm_chat.assert_not_called()
