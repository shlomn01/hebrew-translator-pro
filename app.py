from __future__ import annotations

import streamlit as st

from src.chunking.splitter import split_text
from src.config import settings
from src.export.docx_export import export_to_docx
from src.export.pdf_export import export_to_pdf
from src.parsers.router import UnsupportedFileType, parse_document
from src.pipeline.chain import translate_chunk
from src.pipeline.models import TranslationInput
from src.ui.chunk_review import render_chunk_review
from src.ui.progress import render_progress
from src.ui.sidebar import get_languages, render_sidebar

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Hebrew Translator Pro",
    page_icon="📜",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------
DEFAULTS = {
    "stage": "UPLOAD",
    "uploaded_file": None,
    "raw_text": "",
    "chunks": [],
    "translation_direction": "Hebrew → English",
    "target_audience": "",
    "translation_goal": "",
    "current_chunk_index": 0,
    "results": [],
    "approved_translations": [],
    "chunk_status": [],
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ---------------------------------------------------------------------------
# Sidebar (always visible)
# ---------------------------------------------------------------------------
render_sidebar()

# ---------------------------------------------------------------------------
# Main content — state machine
# ---------------------------------------------------------------------------
st.title("Hebrew Translator Pro")

stage = st.session_state.stage

# === UPLOAD ================================================================
if stage == "UPLOAD":
    st.markdown(
        "Upload a **PDF** or **DOCX** document to get started. "
        "Configure the translation settings in the sidebar."
    )

    if st.session_state.uploaded_file is not None:
        file = st.session_state.uploaded_file
        try:
            with st.spinner("Extracting text..."):
                raw_text = parse_document(file, file.name)

            if not raw_text.strip():
                st.error("No text could be extracted from this document.")
            else:
                st.session_state.raw_text = raw_text
                st.session_state.stage = "CONFIGURE"
                st.rerun()

        except UnsupportedFileType as e:
            st.error(str(e))

# === CONFIGURE =============================================================
elif stage == "CONFIGURE":
    st.subheader("Document Preview")
    preview = st.session_state.raw_text[:2000]
    st.text_area(
        "Extracted text (first 2000 characters)",
        value=preview,
        height=200,
        disabled=True,
    )
    st.caption(f"Total length: {len(st.session_state.raw_text):,} characters")

    # Validation
    ready = True
    if not st.session_state.get("target_audience", "").strip():
        st.warning("Please enter a target audience in the sidebar.")
        ready = False
    if not st.session_state.get("translation_goal", "").strip():
        st.warning("Please enter a translation goal in the sidebar.")
        ready = False
    if not settings.available_providers:
        st.error("No API key set. Add GOOGLE_API_KEY or ANTHROPIC_API_KEY to your .env file.")
        ready = False

    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("Start Translation", type="primary", disabled=not ready):
            chunks = split_text(st.session_state.raw_text)
            st.session_state.chunks = chunks
            st.session_state.results = [None] * len(chunks)
            st.session_state.approved_translations = [""] * len(chunks)
            st.session_state.chunk_status = ["pending"] * len(chunks)
            st.session_state.current_chunk_index = 0
            st.session_state.stage = "TRANSLATING"
            st.rerun()
    with col2:
        if st.button("← Re-upload"):
            st.session_state.stage = "UPLOAD"
            st.session_state.uploaded_file = None
            st.session_state.raw_text = ""
            st.rerun()

# === TRANSLATING ===========================================================
elif stage == "TRANSLATING":
    st.subheader("Translating...")

    source_lang, target_lang = get_languages()
    input_meta = TranslationInput(
        source_text="",  # filled per chunk
        source_lang=source_lang,
        target_lang=target_lang,
        translation_goal=st.session_state.translation_goal,
        target_audience=st.session_state.target_audience,
        enabled_experts=st.session_state.get(
            "enabled_experts", ["Literal", "Editor", "SME", "Audience Adaptor"]
        ),
        target_length=st.session_state.get("target_length", "Original"),
        quality_threshold=st.session_state.get("quality_threshold", 9),
        max_iterations=st.session_state.get("max_iterations", 3),
    )

    chunks = st.session_state.chunks
    total = len(chunks)
    progress_placeholder = st.empty()
    status_placeholder = st.empty()

    for i, chunk in enumerate(chunks):
        if st.session_state.chunk_status[i] != "pending":
            continue

        with progress_placeholder.container():
            render_progress(i, total, 0)
        with status_placeholder.container():
            st.info(f"Processing chunk {i + 1} of {total}...")

        with st.spinner(f"Translating chunk {i + 1}/{total}..."):
            result = translate_chunk(
                chunk, input_meta,
                provider=st.session_state.get("llm_provider", ""),
            )

        st.session_state.results[i] = result
        st.session_state.chunk_status[i] = "translated"

    progress_placeholder.empty()
    status_placeholder.empty()

    st.session_state.current_chunk_index = 0
    st.session_state.stage = "REVIEWING"
    st.rerun()

# === REVIEWING =============================================================
elif stage == "REVIEWING":
    render_chunk_review()

    # Show "Proceed to Export" when all approved
    if all(s == "approved" for s in st.session_state.chunk_status):
        st.divider()
        if st.button("Proceed to Export →", type="primary"):
            st.session_state.stage = "EXPORT"
            st.rerun()

# === EXPORT ================================================================
elif stage == "EXPORT":
    st.subheader("Export")
    st.markdown("All chunks approved. Your translated document is ready for export.")

    # Show full translation preview
    full_translation = "\n\n".join(st.session_state.approved_translations)
    st.text_area(
        "Full translated document",
        value=full_translation,
        height=400,
        disabled=True,
    )

    _, target_lang = get_languages()

    col_docx, col_pdf = st.columns(2)
    with col_docx:
        docx_buf = export_to_docx(st.session_state.approved_translations, target_lang)
        st.download_button(
            label="Download DOCX",
            data=docx_buf,
            file_name="translation.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    with col_pdf:
        pdf_buf = export_to_pdf(st.session_state.approved_translations, target_lang)
        st.download_button(
            label="Download PDF",
            data=pdf_buf,
            file_name="translation.pdf",
            mime="application/pdf",
        )

    st.divider()
    col_back, col_new = st.columns(2)
    with col_back:
        if st.button("← Back to Review"):
            st.session_state.stage = "REVIEWING"
            st.rerun()
    with col_new:
        if st.button("Start New Translation"):
            for key, value in DEFAULTS.items():
                st.session_state[key] = value
            st.rerun()
