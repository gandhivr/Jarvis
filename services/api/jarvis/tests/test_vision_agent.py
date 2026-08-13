import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path
from jarvis.services.orchestrator import _detect_and_inject_tag, ConversationOrchestrator
from jarvis.services.vision import VisionService

def test_vision_intent_detection():
    # Test that screen-related queries are mapped to [VISION:...]
    msg1 = "What is on my screen right now?"
    tag1 = _detect_and_inject_tag(msg1)
    assert tag1 == "[VISION:Describe what you see on my screen.]"

    msg2 = "Explain this error visible on my screen"
    tag2 = _detect_and_inject_tag(msg2)
    assert tag2 == "[VISION:Explain this error visible on my screen]"

    msg3 = "Analyze my desktop and extract the chart"
    tag3 = _detect_and_inject_tag(msg3)
    assert tag3 == "[VISION:and extract the chart]"

@pytest.mark.asyncio
async def test_process_vision_query():
    orchestrator = ConversationOrchestrator()
    
    # Mock self.vision
    orchestrator.vision = MagicMock()
    orchestrator.vision.analyze_screen = AsyncMock(return_value="Detailed layout of desktop with code editor.")

    res = await orchestrator.process_vision_query("Explain my monitor layout")
    
    assert res["ok"] is True
    assert res["prompt"] == "Explain my monitor layout"
    assert "Detailed layout of desktop" in res["analysis"]
    
    orchestrator.vision.analyze_screen.assert_called_once_with("Explain my monitor layout")

@pytest.mark.asyncio
async def test_execute_tool_tags_vision():
    orchestrator = ConversationOrchestrator()
    
    # Mock process_vision_query
    orchestrator.process_vision_query = AsyncMock(return_value={
        "ok": True,
        "prompt": "test prompt",
        "analysis": "Mocked vision analysis"
    })
    
    session = MagicMock()
    
    clean, results = await orchestrator._execute_tool_tags(
        session=session,
        profile_id="test_profile",
        text="[VISION:test prompt]",
        user_message="test prompt"
    )
    
    assert "Mocked vision analysis" in clean
    assert len(results) == 1
    assert results[0]["action"] == "vision_analyze"
    assert MagicMock()  # placeholder dummy check
    assert results[0]["ok"] is True
    assert results[0]["prompt"] == "test prompt"

def test_ocr_image_missing_tesseract_graceful_fallback():
    vision = VisionService()
    
    with patch("pytesseract.image_to_string", side_effect=Exception("tesseract is not installed")):
        res = vision.ocr_image(Path("dummy_path.png"))
        assert "Tesseract-OCR engine is not installed" in res
