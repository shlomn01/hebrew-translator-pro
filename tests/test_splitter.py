from __future__ import annotations

from src.chunking.splitter import split_text


def test_split_short_text():
    """Short text should remain as a single chunk."""
    text = "This is a short sentence."
    chunks = split_text(text)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_split_long_text():
    """Long text should be split into multiple chunks."""
    text = "This is a test sentence. " * 200  # ~5000 chars
    chunks = split_text(text)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 1600  # chunk_size + some tolerance


def test_split_preserves_content():
    """All content should be present across chunks (minus overlap duplicates)."""
    text = "Sentence one. Sentence two. Sentence three."
    chunks = split_text(text)
    joined = " ".join(chunks)
    assert "Sentence one" in joined
    assert "Sentence three" in joined
