from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, UploadFile

from jarvis.services.vision import VisionService

router = APIRouter()
vision = VisionService()


@router.post("/vision/screenshot")
async def screenshot(background_tasks: BackgroundTasks):
    path = vision.capture_screenshot()
    background_tasks.add_task(path.unlink, missing_ok=True)
    from fastapi.responses import FileResponse
    return FileResponse(path, media_type="image/png")


@router.post("/vision/analyze")
async def analyze(prompt: str = "Describe this screen."):
    result = await vision.analyze_screen(prompt)
    return {"analysis": result}


@router.post("/vision/ocr")
async def ocr(file: UploadFile = File(...)):
    import tempfile

    data = await file.read()
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        f.write(data)
        path = Path(f.name)
    try:
        text = vision.ocr_image(path)
        return {"text": text}
    finally:
        path.unlink(missing_ok=True)


@router.post("/documents/pdf/summarize")
async def pdf_summarize(file: UploadFile = File(...)):
    import tempfile

    data = await file.read()
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(data)
        path = Path(f.name)
    try:
        summary = await vision.summarize_pdf(path)
        return {"summary": summary}
    finally:
        path.unlink(missing_ok=True)
