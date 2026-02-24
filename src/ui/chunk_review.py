from __future__ import annotations

import streamlit as st


def _approve_chunk(idx: int):
    """Callback: approve the current chunk and advance."""
    edited = st.session_state.get(f"edited_text_{idx}", "")
    st.session_state.approved_translations[idx] = edited
    st.session_state.chunk_status[idx] = "approved"

    # Advance to next unapproved chunk, or move to EXPORT
    next_idx = _find_next_unapproved(idx + 1)
    if next_idx is not None:
        st.session_state.current_chunk_index = next_idx
    elif all(s == "approved" for s in st.session_state.chunk_status):
        st.session_state.stage = "EXPORT"


def _rerun_chunk(idx: int):
    """Callback: mark chunk for re-translation."""
    st.session_state.chunk_status[idx] = "pending"
    st.session_state.stage = "TRANSLATING"


def _go_to_chunk(idx: int):
    """Callback: navigate to a specific chunk."""
    st.session_state.current_chunk_index = idx


def _find_next_unapproved(start: int) -> int | None:
    """Find the next chunk that isn't approved, starting from `start`."""
    statuses = st.session_state.chunk_status
    for i in range(start, len(statuses)):
        if statuses[i] != "approved":
            return i
    return None


def render_chunk_review():
    """Render the review UI for the current chunk.

    Shows source text, all 4 expert stage outputs, and an editable
    final translation with Approve / Re-run / navigation buttons.
    """
    idx = st.session_state.current_chunk_index
    total = len(st.session_state.chunks)
    result = st.session_state.results[idx]

    st.subheader(f"Chunk {idx + 1} of {total}")

    # Status badge
    status = st.session_state.chunk_status[idx]
    if status == "approved":
        st.success("Approved")
    else:
        st.info("Pending review")

    # Two-column layout: source vs. translation
    col_source, col_translation = st.columns(2)

    with col_source:
        st.markdown("**Source text**")
        st.text_area(
            "Source",
            value=result.source_text,
            height=250,
            disabled=True,
            label_visibility="collapsed",
        )

    with col_translation:
        st.markdown("**Final translation** (editable)")
        # Pre-populate with approved text if exists, otherwise pipeline output
        current_text = st.session_state.approved_translations[idx] or result.final_translation
        st.text_area(
            "Translation",
            value=current_text,
            height=250,
            key=f"edited_text_{idx}",
            label_visibility="collapsed",
        )

    # Critic score and iteration info
    if result.critic_scores:
        final_score = result.critic_scores[-1]
        score_color = "green" if final_score >= 8 else "orange" if final_score >= 5 else "red"
        st.markdown(
            f"**Critic score:** :{score_color}[{final_score}/10] "
            f"| **Iterations:** {result.iterations_used}"
        )

    # Collapsible intermediate stages
    with st.expander("Stage 1: Literal Translation"):
        st.write(result.literal_translation)

    if result.edited_translation:
        with st.expander("Stage 2: Editor"):
            st.write(result.edited_translation)

    if result.sme_translation:
        with st.expander("Stage 3: Subject Matter Expert"):
            st.write(result.sme_translation)

    # Critic feedback history
    if result.critic_feedback:
        with st.expander(f"Critic Feedback ({len(result.critic_feedback)} rounds)"):
            for i, (score, fb) in enumerate(
                zip(result.critic_scores, result.critic_feedback)
            ):
                st.markdown(f"**Round {i + 1}** (score: {score}/10)")
                st.write(fb)
                if i < len(result.critic_feedback) - 1:
                    st.divider()

    # Action buttons
    btn_cols = st.columns([1, 1, 1, 1])

    with btn_cols[0]:
        st.button(
            "← Previous",
            disabled=(idx == 0),
            on_click=_go_to_chunk,
            args=(max(0, idx - 1),),
            key=f"prev_{idx}",
        )

    with btn_cols[1]:
        st.button(
            "Approve ✓",
            type="primary",
            on_click=_approve_chunk,
            args=(idx,),
            key=f"approve_{idx}",
        )

    with btn_cols[2]:
        st.button(
            "Re-run",
            on_click=_rerun_chunk,
            args=(idx,),
            key=f"rerun_{idx}",
        )

    with btn_cols[3]:
        st.button(
            "Next →",
            disabled=(idx >= total - 1),
            on_click=_go_to_chunk,
            args=(min(total - 1, idx + 1),),
            key=f"next_{idx}",
        )

    # Overview: show approval status of all chunks
    st.divider()
    st.markdown("**Chunk overview**")
    overview_cols = st.columns(min(total, 10))
    for i in range(min(total, len(overview_cols))):
        with overview_cols[i]:
            s = st.session_state.chunk_status[i]
            label = f"{'✓' if s == 'approved' else '○'} {i + 1}"
            st.button(
                label,
                key=f"overview_{i}",
                on_click=_go_to_chunk,
                args=(i,),
                use_container_width=True,
            )
