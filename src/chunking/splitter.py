from __future__ import annotations

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import settings


def create_splitter() -> RecursiveCharacterTextSplitter:
    """Create a text splitter configured for translation-sized chunks."""
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=[
            "\n\n\n",  # Section breaks
            "\n\n",    # Paragraph breaks (primary split point)
            "\n",      # Line breaks
            ". ",      # Sentence boundaries
            "? ",
            "! ",
            " ",       # Word boundaries
            "",        # Character-level fallback
        ],
        length_function=len,
    )


def split_text(text: str) -> list[str]:
    """Split text into chunks for translation.

    Args:
        text: The full document text.

    Returns:
        List of text chunks.
    """
    splitter = create_splitter()
    return splitter.split_text(text)
