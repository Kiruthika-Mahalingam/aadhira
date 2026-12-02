"""
ocr.py
------
Phase 8 (OCR for scanned documents) - NOT part of the current build scope
(Phases 1-5). Kept as a working placeholder module so the project structure
matches the full 10-phase design and OCR can be wired into app.py later
without restructuring anything else.

To activate this phase:
  1. Install Tesseract OCR on your system (not just the Python package):
     https://github.com/UB-Mannheim/tesseract/wiki  (Windows installer)
  2. Ensure pytesseract can find it (set pytesseract.pytesseract.tesseract_cmd
     if it's not on PATH).
  3. Import OCRReader in app.py and add an endpoint that calls extract_text()
     on uploaded scanned PDFs/images before passing the result into
     analyzer.DocumentAnalyzer, exactly like a normal text-based document.
"""

from pathlib import Path
from typing import Union

from utils.logger import logger

try:
    import pytesseract
    from PIL import Image
    _OCR_AVAILABLE = True
except ImportError:
    _OCR_AVAILABLE = False


class OCRReader:
    """Extracts text from scanned/image-based documents via Tesseract OCR."""

    @staticmethod
    def is_available() -> bool:
        return _OCR_AVAILABLE

    @staticmethod
    def extract_text_from_image(image_input: Union[str, Path, object]) -> str:
        if not _OCR_AVAILABLE:
            raise RuntimeError(
                "OCR dependencies not available. Install pytesseract + Pillow "
                "and the Tesseract binary."
            )
        try:
            if isinstance(image_input, (str, Path)):
                file_path = Path(image_input)
                logger.info(f"Running OCR on {file_path.name}")
                image = Image.open(file_path)
            else:
                image = image_input
                logger.info("Running OCR on rendered page image")
            return pytesseract.image_to_string(image)
        except Exception as exc:
            logger.warning(f"OCR extraction failed: {exc}")
            return ""

