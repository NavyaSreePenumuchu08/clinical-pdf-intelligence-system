from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import fitz  # PyMuPDF
from PIL import Image
import io

@dataclass
class PageExtraction:
    page_number: int
    text: str
    used_ocr: bool

def _render_page_to_pil(page: fitz.Page, zoom: float = 2.0) -> Image.Image:
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    return Image.open(io.BytesIO(pix.tobytes("png")))

def extract_text_hybrid(
    pdf_path: str,
    min_text_chars: int = 50,
    enable_ocr: bool = True,
) -> Dict[str, Any]:
    """
    Extract text from a PDF:
    - Use selectable text when available
    - If a page has very little text, optionally OCR it (PaddleOCR)
    Returns dict with per-page info + full text.
    """
    doc = fitz.open(pdf_path)

    ocr = None
    if enable_ocr:
        try:
            from paddleocr import PaddleOCR
            ocr = PaddleOCR(use_angle_cls=True, lang="en")
        except Exception as e:
            # OCR is optional; we proceed without it
            ocr = None

    pages: List[PageExtraction] = []
    full_text_parts: List[str] = []

    for i in range(len(doc)):
        page = doc[i]
        txt = page.get_text("text").strip()

        used_ocr = False
        if (len(txt) < min_text_chars) and ocr is not None:
            # OCR fallback
            img = _render_page_to_pil(page, zoom=2.0)
            result = ocr.ocr(img, cls=True)

            ocr_lines = []
            if result:
                for line in result[0]:
                    ocr_lines.append(line[1][0])
            txt = "\n".join(ocr_lines).strip()
            used_ocr = True

        pages.append(PageExtraction(page_number=i + 1, text=txt, used_ocr=used_ocr))
        if txt:
            full_text_parts.append(f"\n\n--- Page {i+1} ---\n{txt}")

    doc.close()

    return {
        "pdf_path": pdf_path,
        "pages": [p.__dict__ for p in pages],
        "full_text": "\n".join(full_text_parts).strip(),
    }
