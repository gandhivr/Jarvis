import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from jarvis.services.orchestrator import _detect_and_inject_tag, ConversationOrchestrator
from jarvis.services.research_agent import ResearchAgentService

def test_research_intent_detection():
    # Test that research phrases are correctly mapped to [RESEARCH:...]
    msg1 = "Suggest the five best phones under 15000"
    tag1 = _detect_and_inject_tag(msg1)
    assert tag1 == "[RESEARCH:five best phones under 15000]"

    msg2 = "Compare Python vs Go for backend development"
    tag2 = _detect_and_inject_tag(msg2)
    assert tag2 == "[RESEARCH:python vs go backend development]"

    msg3 = "what is the documentation for FastAPI router?"
    tag3 = _detect_and_inject_tag(msg3)
    assert tag3 == "[RESEARCH:what is documentation fastapi router?]"

    # Test explicit RAG tags are parsed directly
    msg4 = "[RESEARCH:test explicit query]"
    tag4 = _detect_and_inject_tag(msg4)
    assert tag4 == "[RESEARCH:test explicit query]"

    msg5 = "[WEBNAV:test explicit webnav]"
    tag5 = _detect_and_inject_tag(msg5)
    assert tag5 == "[WEBNAV:test explicit webnav]"


@pytest.mark.asyncio
async def test_research_agent_react_loop_search():
    agent = ResearchAgentService()
    
    # Mock LLM calls to simulate search action then finalize action
    agent.llm.chat = AsyncMock()
    agent.llm.chat.side_effect = [
        '{"action": "search", "query": "nvidia stock price"}',
        '{"action": "finalize", "report": "# Nvidia Report\\nNvidia stock price is high."}'
    ]

    agent.automation.web_search = AsyncMock(return_value=[
        {"url": "https://example.com/nvidia", "title": "Nvidia Stock Info", "snippet": "Trading at 120 USD"}
    ])

    res = await agent.run_research_loop("nvidia stock price")

    assert res["ok"] is True
    assert "nvidia stock price" in res["actions_taken"][0]
    assert "Nvidia stock price is high" in res["summary"]
    assert agent.automation.web_search.call_count == 1
    assert agent.llm.chat.call_count == 2


@pytest.mark.asyncio
async def test_research_agent_react_loop_navigate():
    agent = ResearchAgentService()
    
    # Mock LLM calls to simulate search action then navigate action then finalize action
    agent.llm.chat = AsyncMock()
    agent.llm.chat.side_effect = [
        '{"action": "search", "query": "weather in tokyo"}',
        '{"action": "navigate", "url": "https://example.com/tokyo"}',
        '{"action": "finalize", "report": "It is sunny in Tokyo."}'
    ]

    agent.automation.web_search = AsyncMock(return_value=[
        {"url": "https://example.com/tokyo", "title": "Tokyo Weather Details", "snippet": "Live temperature"}
    ])
    agent.automation.browser_navigate = AsyncMock(return_value="Detailed Weather: Sunny and 22C")

    res = await agent.run_research_loop("weather in tokyo")

    assert res["ok"] is True
    assert "search: weather in tokyo" in res["actions_taken"]
    assert "navigate: https://example.com/tokyo" in res["actions_taken"]
    assert "It is sunny in Tokyo." in res["summary"]
    assert agent.automation.web_search.call_count == 1
    assert agent.automation.browser_navigate.call_count == 1
    assert agent.llm.chat.call_count == 3


@pytest.mark.asyncio
async def test_orchestrator_research_integration():
    orchestrator = ConversationOrchestrator()
    session = MagicMock()

    mock_agent_service = MagicMock()
    mock_agent_service.run_research_loop = AsyncMock(return_value={
        "ok": True,
        "query": "electric cars reviews",
        "summary": "Mocked detailed report about electric cars.",
        "actions_taken": ["search: electric cars"]
    })

    with patch("jarvis.services.research_agent.ResearchAgentService", return_value=mock_agent_service):
        clean, results = await orchestrator._execute_tool_tags(
            session=session,
            profile_id="test_profile",
            text="[RESEARCH:electric cars reviews]",
            user_message="electric cars reviews"
        )

    assert "Mocked detailed report about electric cars." in clean
    assert len(results) == 1
    assert results[0]["action"] == "research_web"
    assert results[0]["ok"] is True
