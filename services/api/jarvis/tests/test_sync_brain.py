import pytest
import asyncio
import os
import shutil
import time
from pathlib import Path
from unittest.mock import AsyncMock, patch
from jarvis.services.sync_brain import BrainSyncService

@pytest.fixture
def sync_service(tmp_path):
    # Point service to a temporary workspace directory
    service = BrainSyncService(workspace_path=str(tmp_path))
    # Pre-create brain directory
    (tmp_path / "brain").mkdir(exist_ok=True)
    # Pre-create dummy files
    (tmp_path / "brain" / "master-memory.md").write_text("Master memory info", encoding="utf-8")
    (tmp_path / "brain" / "memory.md").write_text("Memory state", encoding="utf-8")
    (tmp_path / "brain" / "patterns.md").write_text("Patterns", encoding="utf-8")
    (tmp_path / "brain" / "decisions.md").write_text("Decisions", encoding="utf-8")
    (tmp_path / "brain" / "mistakes.md").write_text("Mistakes", encoding="utf-8")
    return service

def test_detect_recent_changes(sync_service, tmp_path):
    # 1. Create a modified file in workspace root
    file1 = tmp_path / "file1.py"
    file1.write_text("print('hello')", encoding="utf-8")

    # 2. Create files in ignored directories to verify they are skipped
    venv_dir = tmp_path / ".venv"
    venv_dir.mkdir(exist_ok=True)
    (venv_dir / "lib.py").write_text("some lib code", encoding="utf-8")

    git_dir = tmp_path / ".git"
    git_dir.mkdir(exist_ok=True)
    (git_dir / "config").write_text("git config", encoding="utf-8")

    brain_dir = tmp_path / "brain"
    (brain_dir / "some_brain_info.md").write_text("ignored file", encoding="utf-8")

    # Run detection
    modified = sync_service.detect_recent_changes(max_age_seconds=60)
    
    assert "file1.py" in modified
    assert ".venv/lib.py" not in [f.replace("\\", "/") for f in modified]
    assert ".git/config" not in [f.replace("\\", "/") for f in modified]
    assert "brain/some_brain_info.md" not in [f.replace("\\", "/") for f in modified]

@pytest.mark.asyncio
@patch('jarvis.services.llm.LLMService.chat', new_callable=AsyncMock)
async def test_sync_memory_agent_updates_files(mock_llm_chat, sync_service, tmp_path):
    # Mock LLM chat output with separator file blocks
    mock_llm_chat.return_value = (
        "Here are the updates:\n\n"
        "--- FILE: brain/memory.md ---\n"
        "New memory content\n"
        "--- END FILE ---\n\n"
        "--- FILE: brain/decisions.md ---\n"
        "New decisions content\n"
        "--- END FILE ---\n"
    )

    # Trigger memory sync
    res = await sync_service.sync_memory_agent(["file1.py"], task_description="Unit Test Task")

    assert res["success"] is True
    # Verify exact files are updated
    assert "brain/memory.md" in res["updated_files"]
    assert "brain/decisions.md" in res["updated_files"]
    
    # Assert contents are written correctly
    assert (tmp_path / "brain" / "memory.md").read_text(encoding="utf-8") == "New memory content"
    assert (tmp_path / "brain" / "decisions.md").read_text(encoding="utf-8") == "New decisions content"
    # Ensure untouched files are still intact
    assert (tmp_path / "brain" / "master-memory.md").read_text(encoding="utf-8") == "Master memory info"

@pytest.mark.asyncio
async def test_sync_memory_agent_empty_changes(sync_service):
    # Run with empty modified list, should return immediately without making LLM call
    res = await sync_service.sync_memory_agent([], task_description="No Task")
    assert res["success"] is True
    assert res["updated_files"] == []
    assert "No changes detected" in res["message"]
