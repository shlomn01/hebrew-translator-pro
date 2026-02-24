from __future__ import annotations

import pdfplumber


def extract_text_from_pdf(file) -> str:
    """Extract text from a PDF file.

    Args:
        file: A file path (str) or file-like object (e.g. Streamlit UploadedFile).

    Returns:
        Extracted text with pages separated by double newlines.
    """
    pages = []
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages.append(text.strip())
    return "\n\n".join(pages)
