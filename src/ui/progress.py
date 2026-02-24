from __future__ import annotations

import streamlit as st

STAGE_NAMES = [
    "Literal Translation",
    "Editor Review",
    "SME Review",
    "Audience Adaptation",
]


def render_progress(current_chunk: int, total_chunks: int, current_stage: int = 0):
    """Render a progress bar and status text during translation.

    Args:
        current_chunk: Zero-based index of the chunk being processed.
        total_chunks: Total number of chunks.
        current_stage: Zero-based index of the current expert stage (0-3).
    """
    overall = (current_chunk * 4 + current_stage + 1) / (total_chunks * 4)
    st.progress(overall)
    st.caption(
        f"Chunk {current_chunk + 1}/{total_chunks} — "
        f"Stage: {STAGE_NAMES[current_stage]}"
    )
