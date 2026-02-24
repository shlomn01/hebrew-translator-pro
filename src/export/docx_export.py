from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn


def export_to_docx(chunks: list[str], target_lang: str) -> BytesIO:
    """Build a DOCX document from approved translated chunks.

    Args:
        chunks: List of approved translation strings.
        target_lang: "Hebrew" or "English" — controls RTL paragraph direction.

    Returns:
        BytesIO buffer containing the DOCX file.
    """
    doc = Document()
    is_rtl = target_lang == "Hebrew"

    for chunk in chunks:
        for paragraph_text in chunk.split("\n"):
            text = paragraph_text.strip()
            if not text:
                continue
            para = doc.add_paragraph(text)
            if is_rtl:
                _set_rtl(para)

    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf


def _set_rtl(paragraph):
    """Set a paragraph to right-to-left direction and right alignment."""
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pPr = paragraph._element.get_or_add_pPr()
    bidi = pPr.makeelement(qn("w:bidi"), {})
    pPr.append(bidi)
