# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Hebrew Translator Pro is a multi-agent Hebrew↔English translation tool. It uses a LangChain "Chain of Experts" pipeline (4 configurable expert stages + a Critic loop) with a Streamlit web interface and human-in-the-loop approval per chunk.

## Commands

```bash
# Run the app
source .venv/bin/activate
streamlit run app.py

# Run all tests
pytest tests/

# Run a single test file
pytest tests/test_export.py -v

# Lint
ruff check src/ app.py

# Lint with auto-fix
ruff check --fix src/ app.py

# Install dependencies (after modifying pyproject.toml)
pip install -e ".[dev]"
```

## Architecture

### State Machine (app.py)

The Streamlit app is a linear state machine stored in `st.session_state.stage`:

```
UPLOAD → CONFIGURE → TRANSLATING → REVIEWING → EXPORT
```

All mutable state lives in `st.session_state`. Button callbacks use `on_click` to mutate state (avoids Streamlit rerun issues). Translation is guarded by `chunk_status` checks to prevent re-execution on rerun.

### Iterative Chain of Experts + Critic (src/pipeline/)

The translation pipeline runs selected experts, then a **Critic** scores the result. If the score is below the quality threshold, experts re-run with the Critic's feedback (up to `MAX_ITERATIONS` times):

```
chunk → Experts → Critic → score >= threshold? → YES → done
                    ↓ NO (+ feedback)
                    └→ re-run Experts with feedback (loop)
```

**Experts** (user-selectable via sidebar checkboxes):
1. **Literal Translator** (always on) → raw faithful translation
2. **Editor** → grammar, fluency, coherence
3. **Subject Matter Expert** → domain-specific accuracy
4. **Audience Adaptor** → tone/register for target audience

**Critic** — a harsh evaluator that scores 1-10 and provides specific, actionable feedback. Response format: `SCORE: <int>\nFEEDBACK: <text>`. Parsed by `_parse_critic_response()` in `chain.py`.

Each stage is `ChatPromptTemplate | ChatAnthropic | StrOutputParser`. Expert prompts accept a `{feedback_block}` variable that is empty on the first iteration and populated with Critic feedback on subsequent iterations.

### Key Modules

- `src/config.py` — pydantic-settings config loading from `.env` (API key, model, chunk params)
- `src/parsers/` — PDF (pdfplumber) and DOCX (python-docx) text extraction, routed by file extension
- `src/chunking/splitter.py` — `RecursiveCharacterTextSplitter` with paragraph-aware separators (1500 char chunks, 200 overlap)
- `src/pipeline/prompts.py` — 4 expert + 1 critic prompt templates; experts accept `{feedback_block}` for critic re-iteration
- `src/pipeline/chain.py` — iterative pipeline with critic loop; `translate_chunk()` is the main entry point; `_parse_critic_response()` extracts score/feedback
- `src/pipeline/models.py` — `TranslationInput` (includes enabled_experts, quality_threshold, max_iterations) and `TranslationResult` (includes iterations_used, critic_scores, critic_feedback)
- `src/export/` — DOCX and PDF generation with RTL/Hebrew support (python-bidi for bidi reordering)
- `src/ui/` — Streamlit components: sidebar (upload/config), chunk_review (human-in-the-loop), progress

### RTL / Hebrew Handling

- DOCX export: sets `w:bidi` on paragraphs + right alignment for Hebrew output
- PDF export: uses `python-bidi` (`get_display()`) to reorder text for visual rendering, registers a Hebrew-capable system font (Arial Unicode preferred)
- Chunking: paragraph-aware separators work for both Hebrew and English text

## Configuration

Settings in `src/config.py` via environment variables (`.env` file):

| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | (required) | Claude API key |
| `MODEL_NAME` | `claude-sonnet-4-5-20250929` | LLM model |
| `MODEL_TEMPERATURE` | `0.3` | Generation temperature |
| `MODEL_MAX_TOKENS` | `4096` | Max output tokens per stage |
| `CHUNK_SIZE` | `1500` | Characters per chunk |
| `CHUNK_OVERLAP` | `200` | Overlap between chunks |
| `QUALITY_THRESHOLD` | `9` | Critic must score at or above this (1-10) |
| `MAX_ITERATIONS` | `3` | Max expert re-runs if Critic rejects |
| `TARGET_LENGTH` | `Original` | "Concise", "Original", or "Detailed" |

## Testing

Tests are in `tests/` and cover parsers, splitter, pipeline models, and export. Pipeline integration tests (requiring API calls) should be marked with `@pytest.mark.integration` and are not run by default.
