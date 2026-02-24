from __future__ import annotations

from src.parsers.docx_parser import extract_text_from_docx
from src.parsers.pdf_parser import extract_text_from_pdf

SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


class UnsupportedFileType(ValueError):
    """Raised when a file type is not supported."""


def parse_document(file, filename: str) -> str:
    """Route a file to the correct parser based on its extension.

    Args:
        file: A file path (str) or file-like object.
        filename: Original filename, used to detect extension.

    Returns:
        Extracted text as a string.

    Raises:
        UnsupportedFileType: If the file extension is not .pdf or .docx.
    """
    ext = _get_extension(filename)

    if ext == ".pdf":
        return extract_text_from_pdf(file)
    elif ext == ".docx":
        return extract_text_from_docx(file)
    else:
        raise UnsupportedFileType(
            f"Unsupported file type: '{ext}'. Supported types: {', '.join(SUPPORTED_EXTENSIONS)}"
        )


def _get_extension(filename: str) -> str:
    """Extract lowercase file extension from a filename."""
    dot_index = filename.rfind(".")
    if dot_index == -1:
        return ""
    return filename[dot_index:].lower()
