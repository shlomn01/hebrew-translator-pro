from __future__ import annotations

import os
from io import BytesIO

from bidi.algorithm import get_display
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

# Candidate Hebrew-capable fonts on macOS, in priority order
_FONT_CANDIDATES = [
    ("/Library/Fonts/Arial Unicode.ttf", "ArialUnicode"),
    ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", "ArialUnicode"),
    ("/System/Library/Fonts/SFHebrew.ttf", "SFHebrew"),
]

_HEBREW_FONT = None


def _register_hebrew_font() -> str:
    """Register a Hebrew-capable font with reportlab. Returns the font name."""
    global _HEBREW_FONT
    if _HEBREW_FONT is not None:
        return _HEBREW_FONT

    # Try system fonts
    for path, name in _FONT_CANDIDATES:
        if os.path.isfile(path):
            pdfmetrics.registerFont(TTFont(name, path))
            _HEBREW_FONT = name
            return name

    # Try project-local fonts in assets/fonts/
    assets_dir = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "fonts")
    if os.path.isdir(assets_dir):
        for f in os.listdir(assets_dir):
            if f.endswith(".ttf"):
                font_path = os.path.join(assets_dir, f)
                font_name = f.replace(".ttf", "")
                pdfmetrics.registerFont(TTFont(font_name, font_path))
                _HEBREW_FONT = font_name
                return font_name

    # Fallback to Helvetica (won't render Hebrew glyphs correctly)
    _HEBREW_FONT = "Helvetica"
    return _HEBREW_FONT


def export_to_pdf(chunks: list[str], target_lang: str) -> BytesIO:
    """Build a PDF document from approved translated chunks.

    Args:
        chunks: List of approved translation strings.
        target_lang: "Hebrew" or "English" — controls RTL and font choice.

    Returns:
        BytesIO buffer containing the PDF file.
    """
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)

    font_name = _register_hebrew_font()
    is_rtl = target_lang == "Hebrew"

    styles = getSampleStyleSheet()
    body_style = ParagraphStyle(
        "TranslatedBody",
        parent=styles["BodyText"],
        fontName=font_name,
        fontSize=12,
        leading=18,
        alignment=TA_RIGHT if is_rtl else TA_LEFT,
        wordWrap="CJK",  # helps with long non-breaking sequences
    )

    flowables = []
    for chunk in chunks:
        for line in chunk.split("\n"):
            text = line.strip()
            if not text:
                continue
            # Apply bidi algorithm for RTL text so PDF renders correctly
            display_text = get_display(text) if is_rtl else text
            # Escape XML-special chars for reportlab Paragraph
            display_text = (
                display_text
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
            )
            flowables.append(Paragraph(display_text, body_style))
        flowables.append(Spacer(1, 12))

    if not flowables:
        flowables.append(Paragraph("(No content)", body_style))

    doc.build(flowables)
    buf.seek(0)
    return buf
