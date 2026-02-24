from __future__ import annotations

from src.export.docx_export import export_to_docx
from src.export.pdf_export import export_to_pdf


def test_docx_export_returns_bytes():
    chunks = ["Hello world.", "This is a test."]
    buf = export_to_docx(chunks, "English")
    data = buf.read()
    assert len(data) > 0
    # DOCX files start with PK (zip format)
    assert data[:2] == b"PK"


def test_docx_export_rtl():
    chunks = ["שלום עולם"]
    buf = export_to_docx(chunks, "Hebrew")
    data = buf.read()
    assert len(data) > 0


def test_pdf_export_returns_bytes():
    chunks = ["Hello world.", "This is a test."]
    buf = export_to_pdf(chunks, "English")
    data = buf.read()
    assert len(data) > 0
    # PDF files start with %PDF
    assert data[:4] == b"%PDF"


def test_pdf_export_rtl():
    chunks = ["שלום עולם"]
    buf = export_to_pdf(chunks, "Hebrew")
    data = buf.read()
    assert len(data) > 0
