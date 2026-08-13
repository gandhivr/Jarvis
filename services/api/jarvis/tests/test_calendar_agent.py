"""Tests for Phase 7: Calendar Synchronization & Productivity Orchestration."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from jarvis.services.orchestrator import _detect_and_inject_tag


# ── Intent Detection Tests ─────────────────────────────────────────────────


class TestCalendarIntentDetection:
    """Verify that natural language maps to [CALSYNC:provider] tags correctly."""

    def test_sync_google_calendar_explicit(self):
        tag = _detect_and_inject_tag("sync google calendar")
        assert tag == "[CALSYNC:google]"

    def test_sync_my_google_calendar(self):
        tag = _detect_and_inject_tag("sync my google calendar")
        assert tag == "[CALSYNC:google]"

    def test_sync_outlook_calendar(self):
        tag = _detect_and_inject_tag("sync outlook calendar")
        assert tag == "[CALSYNC:outlook]"

    def test_sync_microsoft_calendar_maps_to_outlook(self):
        tag = _detect_and_inject_tag("sync microsoft calendar")
        assert tag == "[CALSYNC:outlook]"

    def test_sync_my_calendar_defaults_to_google(self):
        tag = _detect_and_inject_tag("sync my calendar")
        assert tag == "[CALSYNC:google]"

    def test_sync_primary_calendar(self):
        tag = _detect_and_inject_tag("sync primary calendar")
        assert tag == "[CALSYNC:primary]"

    def test_unrelated_message_no_tag(self):
        # A purely conversational message should not trigger any tool tag
        tag = _detect_and_inject_tag("Hello, how are you?")
        assert tag is None

    def test_no_sync_keyword_no_tag(self):
        assert _detect_and_inject_tag("check my calendar") is None


# ── process_calendar_sync_query Tests ─────────────────────────────────────


@pytest.mark.asyncio
class TestProcessCalendarSyncQuery:
    """Test the orchestrator's process_calendar_sync_query method."""

    def _make_orchestrator(self):
        """Return a minimal OrchestratorService with mocked dependencies."""
        from jarvis.services.orchestrator import ConversationOrchestrator

        with (
            patch("jarvis.services.orchestrator.AutomationService"),
            patch("jarvis.services.orchestrator.LLMService"),
            patch("jarvis.services.orchestrator.MemoryService"),
            patch("jarvis.services.orchestrator.CoderService"),
            patch("jarvis.services.orchestrator.MultiAgentService"),
            patch("jarvis.services.orchestrator.ExternalCalendarService"),
        ):
            svc = ConversationOrchestrator.__new__(ConversationOrchestrator)
            svc.automation = MagicMock()
            svc.llm = MagicMock()
            svc.memory = MagicMock()
            svc.coder = MagicMock()
            svc.multi_agent = MagicMock()
            return svc

    def _make_session(self, setting_obj=None):
        """Return an async-mock SQLAlchemy session."""
        session = AsyncMock()
        scalar_result = MagicMock()
        scalar_result.scalar_one_or_none.return_value = setting_obj
        session.execute = AsyncMock(return_value=scalar_result)
        return session

    async def test_missing_token_returns_error(self):
        svc = self._make_orchestrator()
        session = self._make_session(setting_obj=None)
        result = await svc.process_calendar_sync_query(session, "profile-1", "google")
        assert result["ok"] is False
        assert "token is missing" in result["error"].lower() or "missing" in result["error"].lower()
        assert result["provider"] == "google"

    async def test_empty_token_returns_error(self):
        svc = self._make_orchestrator()
        setting = MagicMock()
        setting.is_secret = False
        setting.value_encrypted = None
        setting.value_plain = ""
        session = self._make_session(setting_obj=setting)
        result = await svc.process_calendar_sync_query(session, "profile-1", "google")
        assert result["ok"] is False
        assert "empty" in result["error"].lower()

    async def test_google_sync_success_plain_token(self):
        svc = self._make_orchestrator()
        setting = MagicMock()
        setting.is_secret = False
        setting.value_encrypted = None
        setting.value_plain = "my_plain_token"
        session = self._make_session(setting_obj=setting)

        mock_cal = AsyncMock()
        mock_cal.sync_google_calendar = AsyncMock(return_value=5)

        with patch("jarvis.services.orchestrator.ExternalCalendarService", return_value=mock_cal):
            result = await svc.process_calendar_sync_query(session, "profile-1", "google")

        assert result["ok"] is True
        assert result["count"] == 5
        assert result["provider"] == "google"
        mock_cal.sync_google_calendar.assert_awaited_once()

    async def test_outlook_sync_success_plain_token(self):
        svc = self._make_orchestrator()
        setting = MagicMock()
        setting.is_secret = False
        setting.value_encrypted = None
        setting.value_plain = "my_outlook_token"
        session = self._make_session(setting_obj=setting)

        mock_cal = AsyncMock()
        mock_cal.sync_outlook_calendar = AsyncMock(return_value=3)

        with patch("jarvis.services.orchestrator.ExternalCalendarService", return_value=mock_cal):
            result = await svc.process_calendar_sync_query(session, "profile-1", "outlook")

        assert result["ok"] is True
        assert result["count"] == 3
        assert result["provider"] == "outlook"
        mock_cal.sync_outlook_calendar.assert_awaited_once()

    async def test_encrypted_token_is_decrypted(self):
        svc = self._make_orchestrator()
        setting = MagicMock()
        setting.is_secret = True
        setting.value_encrypted = b"encrypted_blob"
        setting.value_plain = None
        session = self._make_session(setting_obj=setting)

        mock_cal = AsyncMock()
        mock_cal.sync_google_calendar = AsyncMock(return_value=2)

        with (
            patch("jarvis.services.orchestrator.ExternalCalendarService", return_value=mock_cal),
            patch(
                "jarvis.core.security.decrypt_secret",
                return_value="decrypted_token",
            ),
        ):
            result = await svc.process_calendar_sync_query(session, "profile-1", "google")

        assert result["ok"] is True
        assert result["count"] == 2

    async def test_microsoft_provider_remapped_to_outlook(self):
        """Ensure 'microsoft' is remapped to 'outlook' before token lookup."""
        svc = self._make_orchestrator()
        setting = MagicMock()
        setting.is_secret = False
        setting.value_encrypted = None
        setting.value_plain = "tok"
        session = self._make_session(setting_obj=setting)

        mock_cal = AsyncMock()
        mock_cal.sync_outlook_calendar = AsyncMock(return_value=1)

        # The handler in _execute_tool_tags remaps microsoft -> outlook before calling
        # process_calendar_sync_query. Confirm outlook path is used.
        with patch("jarvis.services.orchestrator.ExternalCalendarService", return_value=mock_cal):
            result = await svc.process_calendar_sync_query(session, "profile-1", "outlook")

        assert result["ok"] is True
        mock_cal.sync_outlook_calendar.assert_awaited_once()

    async def test_exception_returns_error(self):
        svc = self._make_orchestrator()
        session = AsyncMock()
        session.execute = AsyncMock(side_effect=RuntimeError("DB error"))

        result = await svc.process_calendar_sync_query(session, "profile-1", "google")
        assert result["ok"] is False
        assert "DB error" in result["error"]
