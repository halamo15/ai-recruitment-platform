import io
import re

from pypdf import PdfReader


class PDFParseError(Exception):
    """Raised when a PDF is corrupt or has no extractable text."""


def extract_text(pdf_bytes: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages = [(page.extract_text() or "") for page in reader.pages]
    except Exception as exc:  # corrupt / encrypted / not a PDF
        raise PDFParseError(f"Cannot read PDF: {exc}") from exc

    text = re.sub(r"[ \t]+", " ", "\n".join(pages)).strip()
    if not text:
        raise PDFParseError("PDF has no extractable text (scanned file? OCR needed)")
    return text
