from __future__ import annotations

from io import BytesIO

from docx import Document


def extract_text_from_docx(file) -> str:
    """Extract text from a DOCX file.

    Args:
        file: A file path (str) or file-like object (e.g. Streamlit UploadedFile).

    Returns:
        Extracted text with paragraphs separated by newlines.
    """
    if hasattr(file, "read"):
        file = BytesIO(file.read())
    doc = Document(file)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n\n".join(paragraphs)
