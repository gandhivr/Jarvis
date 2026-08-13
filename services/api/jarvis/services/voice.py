"""Speech-to-text (Whisper) and text-to-speech."""

import asyncio
import logging
import os
import tempfile
from pathlib import Path

import edge_tts

from jarvis.core.config import get_settings

logger = logging.getLogger("jarvis.services.voice")

_whisper_model = None
_wake_listener_task: asyncio.Task | None = None
_wake_detected_callbacks: list = []


def _get_whisper():
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel

        settings = get_settings()
        model_name = settings.whisper_model
        try:
            logger.info("Initializing WhisperModel '%s' with %d threads", model_name, settings.whisper_cpu_threads)
            _whisper_model = WhisperModel(
                model_name,
                device="cpu",
                compute_type="int8",
                cpu_threads=settings.whisper_cpu_threads,
            )
        except Exception as e:
            logger.warning("Failed to load WhisperModel '%s': %s. Falling back to 'tiny.en'.", model_name, e)
            if model_name != "tiny.en":
                try:
                    _whisper_model = WhisperModel(
                        "tiny.en",
                        device="cpu",
                        compute_type="int8",
                        cpu_threads=settings.whisper_cpu_threads,
                    )
                except Exception as ex:
                    logger.error("Failed to load fallback WhisperModel 'tiny.en': %s", ex)
                    raise ex
            else:
                raise e
    return _whisper_model


class VoiceService:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def transcribe(self, audio_path: Path) -> str:
        model = _get_whisper()

        def _run():
            segments, _ = model.transcribe(str(audio_path), beam_size=5)
            return " ".join(s.text.strip() for s in segments)

        return await asyncio.to_thread(_run)

    async def transcribe_bytes(self, data: bytes, suffix: str = ".wav") -> str:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
            f.write(data)
            path = Path(f.name)
        try:
            return await self.transcribe(path)
        finally:
            path.unlink(missing_ok=True)

    async def speak(self, text: str, output_path: Path | None = None) -> Path:
        if output_path:
            out = output_path
        else:
            fd, tmp_path = tempfile.mkstemp(suffix=".mp3")
            os.close(fd)
            out = Path(tmp_path)
        communicate = edge_tts.Communicate(text, self.settings.tts_voice)
        await communicate.save(str(out))
        return out

    @property
    def wake_word_active(self) -> bool:
        return _wake_listener_task is not None and not _wake_listener_task.done()

    async def start_wake_word(self, on_detected) -> None:
        global _wake_listener_task
        if self.wake_word_active:
            return
        _wake_detected_callbacks.append(on_detected)
        _wake_listener_task = asyncio.create_task(self._wake_word_loop())

    async def stop_wake_word(self) -> None:
        global _wake_listener_task
        if _wake_listener_task:
            _wake_listener_task.cancel()
            try:
                await _wake_listener_task
            except asyncio.CancelledError:
                pass
            _wake_listener_task = None
        _wake_detected_callbacks.clear()

    async def _wake_word_loop(self) -> None:
        """Simple energy-based wake word via periodic mic check.
        Production: replace with Porcupine or openWakeWord."""
        logger.info("Wake word listener started for: %s", self.settings.wake_word_phrase)
        try:
            while True:
                await asyncio.sleep(2)
                # Placeholder: desktop sends wake events via WebSocket from Web Speech API
        except asyncio.CancelledError:
            logger.info("Wake word listener stopped")

    def notify_wake_detected(self) -> None:
        for cb in list(_wake_detected_callbacks):
            try:
                cb()
            except Exception as e:
                logger.warning("Wake callback error: %s", e)
