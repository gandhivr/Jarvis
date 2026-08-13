"""Screenshot, OCR, PDF summarization."""

import logging
import os
import tempfile
from pathlib import Path

from jarvis.services.llm import LLMService

logger = logging.getLogger("jarvis.services.vision")


class VisionService:
    def __init__(self) -> None:
        self.llm = LLMService()

    def capture_screenshot(self, monitor: int | None = None) -> Path:
        import mss
        from PIL import Image
        from jarvis.core.config import get_settings

        settings = get_settings()
        m_idx = monitor if monitor is not None else settings.default_monitor_index

        with mss.mss() as sct:
            mon = sct.monitors[m_idx + 1] if m_idx < len(sct.monitors) - 1 else sct.monitors[1]
            shot = sct.grab(mon)
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            fd, tmp_path = tempfile.mkstemp(suffix=".png")
            os.close(fd)
            out = Path(tmp_path)
            img.save(out)
            return out

    def ocr_image(self, image_path: Path) -> str:
        import pytesseract
        from PIL import Image
        import shutil
        import sys

        # Configure path on Windows if needed
        if sys.platform == "win32" and not shutil.which("tesseract"):
            common_paths = [
                r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                r"C:\Users\User\AppData\Local\Programs\Tesseract-OCR\tesseract.exe",
                os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe")
            ]
            for path in common_paths:
                if os.path.exists(path):
                    pytesseract.pytesseract.tesseract_cmd = path
                    break

        try:
            img = Image.open(image_path)
            return pytesseract.image_to_string(img)
        except Exception as e:
            logger.warning("OCR Text Extraction failed (Tesseract-OCR engine may be missing or not configured): %s", e)
            return "[Tesseract-OCR engine is not installed or configured. Visual text extraction is unavailable. Please install Tesseract-OCR to enable screen reading, sir.]"

    async def analyze_screen(self, prompt: str = "Describe what you see on this screen.") -> str:
        path = self.capture_screenshot()
        try:
            ocr_text = self.ocr_image(path)
            messages = [
                {
                    "role": "user",
                    "content": f"{prompt}\n\nOCR from screenshot:\n{ocr_text[:8000]}",
                }
            ]
            return await self.llm.chat(messages)
        finally:
            path.unlink(missing_ok=True)

    async def summarize_pdf(self, pdf_path: Path, max_pages: int = 30) -> str:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        pages = []
        for i, page in enumerate(reader.pages[:max_pages]):
            text = page.extract_text() or ""
            pages.append(f"--- Page {i + 1} ---\n{text}")
        combined = "\n".join(pages)[:50000]
        messages = [
            {
                "role": "user",
                "content": f"Summarize this PDF document concisely with key points:\n\n{combined}",
            }
        ]
        return await self.llm.chat(messages)
