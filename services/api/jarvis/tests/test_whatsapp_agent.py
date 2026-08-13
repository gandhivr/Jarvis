import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from jarvis.services.orchestrator import _detect_and_inject_tag, ConversationOrchestrator

def test_whatsapp_intent_detection():
    # Test that whatsapp message queries are mapped correctly to [WHATSAPP:...]
    msg1 = "send whatsapp message to John saying Hello there!"
    tag1 = _detect_and_inject_tag(msg1)
    assert tag1 == "[WHATSAPP:John|Hello there!]"

    msg2 = "message +919876543210 on whatsapp: How are you?"
    tag2 = _detect_and_inject_tag(msg2)
    assert tag2 == "[WHATSAPP:+919876543210|How are you?]"

    msg3 = "whatsapp contact Sarah: Are you free today?"
    tag3 = _detect_and_inject_tag(msg3)
    assert tag3 == "[WHATSAPP:Sarah|Are you free today?]"

    msg4 = "whatsapp +123456789 to say We are starting now"
    tag4 = _detect_and_inject_tag(msg4)
    assert tag4 == "[WHATSAPP:+123456789|We are starting now]"

    msg5 = "send Hello on WhatsApp to Vraj Gandhi"
    tag5 = _detect_and_inject_tag(msg5)
    assert tag5 == "[WHATSAPP:Vraj Gandhi|Hello]"

    msg6 = "send Hello to Vraj Gandhi on WhatsApp"
    tag6 = _detect_and_inject_tag(msg6)
    assert tag6 == "[WHATSAPP:Vraj Gandhi|Hello]"

@pytest.mark.asyncio
async def test_process_whatsapp_query():
    orchestrator = ConversationOrchestrator()
    orchestrator.automation = MagicMock()
    orchestrator.automation.send_whatsapp_message = AsyncMock(return_value={
        "ok": True,
        "details": "Sent successfully",
        "error": None
    })

    res = await orchestrator.process_whatsapp_query("John Doe", "Hello")
    assert res["ok"] is True
    assert res["recipient"] == "John Doe"
    assert res["message_text"] == "Hello"
    assert "Sent successfully" in res["details"]
    
    orchestrator.automation.send_whatsapp_message.assert_called_once_with("John Doe", "Hello")

@pytest.mark.asyncio
async def test_execute_tool_tags_whatsapp():
    orchestrator = ConversationOrchestrator()
    orchestrator.process_whatsapp_query = AsyncMock(return_value={
        "ok": True,
        "recipient": "John Doe",
        "message_text": "Hello text",
        "details": "Sent successfully"
    })

    session = MagicMock()
    clean, results = await orchestrator._execute_tool_tags(
        session=session,
        profile_id="test_profile",
        text="[WHATSAPP:John Doe|Hello text]",
        user_message="test message"
    )

    assert "WhatsApp message sent to `John Doe`" in clean
    assert len(results) == 1
    assert results[0]["action"] == "whatsapp_send"
    assert results[0]["ok"] is True
    assert results[0]["recipient"] == "John Doe"
    assert results[0]["message_text"] == "Hello text"
