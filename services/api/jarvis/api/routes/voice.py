from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, UploadFile
from fastapi.responses import FileResponse

from pydantic import BaseModel

from jarvis.services.voice import VoiceService

router = APIRouter()
voice = VoiceService()


class SpeakRequest(BaseModel):
    message: str


@router.post("/voice/transcribe")
async def transcribe(file: UploadFile = File(...)):
    data = await file.read()
    suffix = Path(file.filename or "audio.wav").suffix
    text = await voice.transcribe_bytes(data, suffix=suffix)
    return {"text": text}


@router.post("/voice/speak")
async def speak(body: SpeakRequest, background_tasks: BackgroundTasks):
    path = await voice.speak(body.message)
    background_tasks.add_task(path.unlink, missing_ok=True)
    return FileResponse(path, media_type="audio/mpeg", filename="speech.mp3")


@router.get("/voice/wake-word/status")
async def wake_status():
    return {"active": voice.wake_word_active}


@router.post("/voice/wake-word/start")
async def wake_start():
    await voice.start_wake_word(lambda: voice.notify_wake_detected())
    return {"active": True}


@router.post("/voice/wake-word/stop")
async def wake_stop():
    await voice.stop_wake_word()
    return {"active": False}
