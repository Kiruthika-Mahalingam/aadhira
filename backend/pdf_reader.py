"""
pdf_reader.py
-------------
Extracts text from PDF files using PyMuPDF (fitz). Used both by the
ingestion pipeline (to build the legal knowledge base) and by Phase 2
document analysis (to read user-uploaded contracts).
"""

from pathlib import Path
from typing import Union

import fitz  # PyMuPDF
from PIL import Image

from ocr import OCRReader
from utils.logger import logger


class PDFReader:
    """Thin wrapper around PyMuPDF for page-aware text extraction with OCR fallback."""

    @staticmethod
    def _ocr_page(page, page_num: int, filename: str) -> str:
        """Render page image and perform OCR if OCRReader is available."""
        if not OCRReader.is_available():
            return ""
        try:
            logger.info(f"Page {page_num} in '{filename}' has no direct text. Running OCR fallback...")
            pix = page.get_pixmap()
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            ocr_text = OCRReader.extract_text_from_image(img)
            return ocr_text.strip()
        except Exception as exc:
            logger.warning(f"OCR fallback failed for page {page_num} of '{filename}': {exc}")
            return ""

    @staticmethod
    def extract_text(file_path: Union[str, Path]) -> str:
        """
        Extract all text from a PDF file, page by page.
        Falls back to OCR if page has no direct text.
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"PDF not found: {file_path}")

        try:
            text_parts = []
            with fitz.open(file_path) as doc:
                logger.info(f"Reading PDF '{file_path.name}' ({doc.page_count} pages)")
                for page_num, page in enumerate(doc, start=1):
                    page_text = page.get_text("text")
                    if page_text.strip():
                        text_parts.append(f"[Page {page_num}]\n{page_text}")
                    else:
                        ocr_text = PDFReader._ocr_page(page, page_num, file_path.name)
                        if ocr_text:
                            text_parts.append(f"[Page {page_num} (OCR)]\n{ocr_text}")
            return "\n\n".join(text_parts)
        except Exception as exc:
            raise ValueError(f"Failed to parse PDF '{file_path.name}': {exc}") from exc

    @staticmethod
    def extract_text_from_bytes(file_bytes: bytes, filename: str = "upload.pdf") -> str:
        """
        Extract text directly from in-memory PDF bytes (used for file uploads).
        Falls back to OCR if page has no direct text.
        """
        try:
            text_parts = []
            with fitz.open(stream=file_bytes, filetype="pdf") as doc:
                logger.info(f"Reading uploaded PDF '{filename}' ({doc.page_count} pages)")
                for page_num, page in enumerate(doc, start=1):
                    page_text = page.get_text("text")
                    if page_text.strip():
                        text_parts.append(f"[Page {page_num}]\n{page_text}")
                    else:
                        ocr_text = PDFReader._ocr_page(page, page_num, filename)
                        if ocr_text:
                            text_parts.append(f"[Page {page_num} (OCR)]\n{ocr_text}")
            return "\n\n".join(text_parts)
        except Exception as exc:
            raise ValueError(f"Failed to parse uploaded PDF '{filename}': {exc}") from exc

