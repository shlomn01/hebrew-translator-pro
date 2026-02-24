from __future__ import annotations

import streamlit as st

from src.config import settings


def _render_provider_selector():
    """Show LLM provider info / selector based on available API keys."""
    available = settings.available_providers
    if not available:
        st.error(
            "No API key set and no local provider available. Add OPENAI_API_KEY, "
            "GOOGLE_API_KEY, or ANTHROPIC_API_KEY to your .env file, or install Ollama."
        )
        return

    if len(available) == 1:
        provider = available[0]
        labels = {
            "ollama": "Ollama (Local)",
            "openai": "OpenAI ChatGPT",
            "google": "Google Gemini",
            "anthropic": "Anthropic Claude",
        }
        label = labels.get(provider, provider)
        st.info(f"LLM Provider: **{label}**")
        st.session_state.llm_provider = provider
    else:
        provider = st.radio(
            "LLM Provider",
            options=available,
            format_func=lambda p: {
                "ollama": "Ollama (Local)",
                "openai": "OpenAI ChatGPT",
                "google": "Google Gemini",
                "anthropic": "Anthropic Claude",
            }.get(p, p),
            key="provider_radio",
        )
        st.session_state.llm_provider = provider


def render_sidebar():
    """Render the sidebar with upload and configuration controls.

    Writes to st.session_state: uploaded_file, translation_direction,
    target_audience, translation_goal, enabled_experts, target_length,
    quality_threshold, llm_provider.
    """
    with st.sidebar:
        st.header("Document Upload")
        uploaded = st.file_uploader(
            "Upload a PDF or DOCX file",
            type=["pdf", "docx"],
            key="file_uploader",
        )
        if uploaded is not None:
            st.session_state.uploaded_file = uploaded

        st.divider()
        st.header("LLM Provider")
        _render_provider_selector()

        st.divider()
        st.header("Translation Settings")

        st.session_state.translation_direction = st.radio(
            "Translation direction",
            options=["Hebrew → English", "English → Hebrew"],
            index=0,
            key="direction_radio",
        )

        st.session_state.target_audience = st.text_input(
            "Target audience",
            placeholder="e.g. Academic researchers, General public, Legal professionals",
            key="audience_input",
        )

        st.session_state.translation_goal = st.text_area(
            "Translation goal",
            placeholder="e.g. Translate a legal contract for review by English-speaking lawyers",
            key="goal_input",
        )

        # --- Expert selection ---
        st.divider()
        st.header("Expert Pipeline")

        # Literal is always enabled (it's the base translation)
        st.checkbox("Literal Translator", value=True, disabled=True, key="expert_literal")
        editor_on = st.checkbox("Editor", value=True, key="expert_editor")
        sme_on = st.checkbox("Subject Matter Expert", value=True, key="expert_sme")
        adaptor_on = st.checkbox("Audience Adaptor", value=True, key="expert_adaptor")

        enabled = ["Literal"]
        if editor_on:
            enabled.append("Editor")
        if sme_on:
            enabled.append("SME")
        if adaptor_on:
            enabled.append("Audience Adaptor")
        st.session_state.enabled_experts = enabled

        # --- Target length ---
        st.divider()
        st.header("Output Controls")

        st.session_state.target_length = st.radio(
            "Target length",
            options=["Concise", "Original", "Detailed"],
            index=1,
            key="length_radio",
        )

        # --- Quality threshold ---
        st.session_state.quality_threshold = st.slider(
            "Quality threshold (Critic)",
            min_value=1,
            max_value=10,
            value=9,
            help=(
                "The Critic must score the translation at or above this "
                "threshold. If not, experts re-run with feedback."
            ),
            key="quality_slider",
        )

        st.session_state.max_iterations = st.slider(
            "Max iterations",
            min_value=1,
            max_value=5,
            value=3,
            help="Maximum number of expert re-runs if the Critic rejects the translation.",
            key="iterations_slider",
        )


def get_languages() -> tuple[str, str]:
    """Return (source_lang, target_lang) based on the selected direction."""
    direction = st.session_state.get("translation_direction", "Hebrew → English")
    if direction == "Hebrew → English":
        return "Hebrew", "English"
    return "English", "Hebrew"
