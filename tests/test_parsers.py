from __future__ import annotations

from src.parsers.router import UnsupportedFileType, _get_extension

import pytest


def test_get_extension_pdf():
    assert _get_extension("document.pdf") == ".pdf"


def test_get_extension_docx():
    assert _get_extension("report.DOCX") == ".docx"


def test_get_extension_none():
    assert _get_extension("noextension") == ""


def test_unsupported_file_type():
    with pytest.raises(UnsupportedFileType):
        from src.parsers.router import parse_document
        parse_document(b"", "file.txt")
