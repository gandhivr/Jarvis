import pytest
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from jarvis.services.multi_agent import MultiAgentService

@pytest.fixture
def multi_agent_service(tmp_path):
    # Set up a MultiAgentService pointing to a temporary workspace
    service = MultiAgentService(workspace_path=str(tmp_path))
    # Pre-create brain directory and dummy files
    brain_dir = tmp_path / "brain"
    brain_dir.mkdir(exist_ok=True)
    (brain_dir / "master-memory.md").write_text("Master memory info", encoding="utf-8")
    (brain_dir / "architecture.md").write_text("Architecture details", encoding="utf-8")
    (brain_dir / "decisions.md").write_text("Strategic decisions", encoding="utf-8")
    (brain_dir / "patterns.md").write_text("Design patterns", encoding="utf-8")
    (brain_dir / "mistakes.md").write_text("Mistakes list", encoding="utf-8")
    (brain_dir / "memory.md").write_text("Memory state", encoding="utf-8")
    return service

@pytest.mark.asyncio
@patch('jarvis.services.llm.LLMService.chat', new_callable=AsyncMock)
@patch('jarvis.services.automation.AutomationService.run_project_validation', new_callable=AsyncMock)
async def test_run_autopilot_success_first_try(mock_validation, mock_llm_chat, multi_agent_service):
    # Mock LLM calls:
    # 1. Architect plan
    # 2. Developer code
    # 3. Reviewer approval
    # 4. Memory update
    mock_llm_chat.side_effect = [
        "Plan: Add a print statement.",  # Architect
        "--- FILE: main.py ---\nprint('hello')\n--- END FILE ---",  # Developer
        "Status: APPROVED\nCode is compliant and follows correct patterns.",  # Reviewer
        "",  # Memory (no brain updates)
    ]

    # Mock validation success
    mock_validation.return_value = {
        "success": True,
        "environment": "python",
        "validation_results": []
    }

    result = await multi_agent_service.run_autopilot("Write a simple hello script")

    assert result["success"] is True
    assert "main.py" in result["files_modified"]
    assert any("All checks passed successfully" in log for log in result["log"])
    # Validate written files
    target_file = Path(multi_agent_service.workspace) / "main.py"
    assert target_file.exists()
    assert target_file.read_text(encoding="utf-8") == "print('hello')"

@pytest.mark.asyncio
@patch('jarvis.services.llm.LLMService.chat', new_callable=AsyncMock)
@patch('jarvis.services.automation.AutomationService.run_project_validation', new_callable=AsyncMock)
async def test_run_autopilot_self_healing_review_rejection(mock_validation, mock_llm_chat, multi_agent_service):
    # Mock LLM calls:
    # 1. Architect plan
    # 2. Developer initial draft
    # 3. Reviewer rejection (loop 1)
    # 4. Developer self-heals (loop 2)
    # 5. Reviewer approval (loop 2)
    # 6. Memory update
    mock_llm_chat.side_effect = [
        "Plan: Write script",  # Architect
        "--- FILE: main.py ---\nprint('hello draft')\n--- END FILE ---",  # Developer Loop 1
        "Status: REJECTED\nPlease change draft to production quality.",  # Reviewer Loop 1
        "--- FILE: main.py ---\nprint('hello prod')\n--- END FILE ---",  # Developer Loop 2
        "Status: APPROVED\nLooks high quality now.",  # Reviewer Loop 2
        "",  # Memory
    ]

    # Mock validation always succeeding
    mock_validation.return_value = {
        "success": True,
        "environment": "python",
        "validation_results": []
    }

    result = await multi_agent_service.run_autopilot("Write a clean script")

    assert result["success"] is True
    # Confirm developer was retried in loop 2 with reviewer feedback context
    assert any("Retrying with feedback context in loop 2" in log for log in result["log"])
    
    # Validate final file content
    target_file = Path(multi_agent_service.workspace) / "main.py"
    assert target_file.read_text(encoding="utf-8") == "print('hello prod')"

@pytest.mark.asyncio
@patch('jarvis.services.llm.LLMService.chat', new_callable=AsyncMock)
@patch('jarvis.services.automation.AutomationService.run_project_validation', new_callable=AsyncMock)
async def test_run_autopilot_self_healing_qa_failure(mock_validation, mock_llm_chat, multi_agent_service):
    # Mock LLM calls:
    # 1. Architect plan
    # 2. Developer initial draft
    # 3. Reviewer approval (loop 1)
    # 4. Developer self-heals (loop 2)
    # 5. Reviewer approval (loop 2)
    # 6. Memory update
    mock_llm_chat.side_effect = [
        "Plan: Write script",  # Architect
        "--- FILE: main.py ---\nprint('buggy code')\n--- END FILE ---",  # Developer Loop 1
        "Status: APPROVED\nSyntax and style look fine.",  # Reviewer Loop 1 (QA fails in validation below)
        "--- FILE: main.py ---\nprint('corrected code')\n--- END FILE ---",  # Developer Loop 2
        "Status: APPROVED\nLooks good.",  # Reviewer Loop 2
        "",  # Memory
    ]

    # Mock validation: fails in loop 1, passes in loop 2
    mock_validation.side_effect = [
        {
            "success": False,
            "environment": "python",
            "validation_results": [{
                "command": "python -m pytest",
                "return_code": 1,
                "stdout": "",
                "stderr": "main.py:1: error: Type mismatch",
                "parsed_errors": [{"file": "main.py", "line": 1, "message": "Type mismatch", "severity": "error"}],
                "parsed_warnings": []
            }]
        },
        {
            "success": True,
            "environment": "python",
            "validation_results": []
        }
    ]

    result = await multi_agent_service.run_autopilot("Write type-safe script")

    assert result["success"] is True
    # Confirm developer was retried in loop 2 with QA validation errors context
    assert any("Retrying with feedback context in loop 2" in log for log in result["log"])
    
    # Validate final file content
    target_file = Path(multi_agent_service.workspace) / "main.py"
    assert target_file.read_text(encoding="utf-8") == "print('corrected code')"

@pytest.mark.asyncio
@patch('jarvis.services.llm.LLMService.chat', new_callable=AsyncMock)
@patch('jarvis.services.automation.AutomationService.run_project_validation', new_callable=AsyncMock)
async def test_run_autopilot_max_loops_termination(mock_validation, mock_llm_chat, multi_agent_service):
    # Mock LLM calls:
    # 1. Architect plan
    # 2. Developer draft 1
    # 3. Reviewer rejection 1
    # 4. Developer draft 2
    # 5. Reviewer rejection 2
    # 6. Developer draft 3
    # 7. Reviewer rejection 3
    # 8. Memory update
    mock_llm_chat.side_effect = [
        "Plan: Write script",  # Architect
        "--- FILE: main.py ---\nprint('draft 1')\n--- END FILE ---",  # Developer 1
        "Status: REJECTED\nStyle issue 1",  # Reviewer 1
        "--- FILE: main.py ---\nprint('draft 2')\n--- END FILE ---",  # Developer 2
        "Status: REJECTED\nStyle issue 2",  # Reviewer 2
        "--- FILE: main.py ---\nprint('draft 3')\n--- END FILE ---",  # Developer 3
        "Status: REJECTED\nStyle issue 3",  # Reviewer 3
        "",  # Memory
    ]

    # Mock validation always succeeding so loop only fails due to reviewer rejection
    mock_validation.return_value = {
        "success": True,
        "environment": "python",
        "validation_results": []
    }

    result = await multi_agent_service.run_autopilot("Write complex script")

    assert result["success"] is False
    assert any("Coordination loop finished after 3 iterations without full success" in log for log in result["log"])
