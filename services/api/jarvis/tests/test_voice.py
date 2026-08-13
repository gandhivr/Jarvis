import pytest
from unittest.mock import MagicMock, patch
from jarvis.services.voice import _get_whisper
from jarvis.core.config import get_settings

@pytest.mark.asyncio
@patch('faster_whisper.WhisperModel')
async def test_get_whisper_threading_and_success(mock_whisper_class):
    # Reset global _whisper_model before the test
    import jarvis.services.voice
    jarvis.services.voice._whisper_model = None

    settings = get_settings()
    settings.whisper_model = "base"
    settings.whisper_cpu_threads = 4

    # Mock instance
    mock_instance = MagicMock()
    mock_whisper_class.return_value = mock_instance

    model = _get_whisper()
    mock_whisper_class.assert_called_once_with(
        "base",
        device="cpu",
        compute_type="int8",
        cpu_threads=4
    )
    assert model == mock_instance

@pytest.mark.asyncio
@patch('faster_whisper.WhisperModel')
async def test_get_whisper_fallback_logic(mock_whisper_class):
    # Reset global _whisper_model before the test
    import jarvis.services.voice
    jarvis.services.voice._whisper_model = None

    settings = get_settings()
    settings.whisper_model = "nonexistent_model"
    settings.whisper_cpu_threads = 2

    # Make the first call fail, and the second call (for tiny.en) succeed
    mock_fallback_instance = MagicMock()
    mock_whisper_class.side_effect = [
        ValueError("Model not found"),  # First call (nonexistent_model)
        mock_fallback_instance          # Second call (tiny.en)
    ]

    model = _get_whisper()
    
    # Assert WhisperModel was called first with nonexistent_model, then tiny.en
    assert mock_whisper_class.call_count == 2
    mock_whisper_class.assert_any_call(
        "nonexistent_model",
        device="cpu",
        compute_type="int8",
        cpu_threads=2
    )
    mock_whisper_class.assert_any_call(
        "tiny.en",
        device="cpu",
        compute_type="int8",
        cpu_threads=2
    )
    assert model == mock_fallback_instance
