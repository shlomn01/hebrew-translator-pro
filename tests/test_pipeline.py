from __future__ import annotations

from src.pipeline.chain import _parse_critic_response
from src.pipeline.models import TranslationInput, TranslationResult


def test_translation_input_creation():
    inp = TranslationInput(
        source_text="Hello world",
        source_lang="English",
        target_lang="Hebrew",
        translation_goal="General translation",
        target_audience="General public",
    )
    assert inp.source_lang == "English"
    assert inp.target_lang == "Hebrew"
    assert inp.quality_threshold == 9
    assert inp.max_iterations == 3


def test_translation_input_custom_values():
    inp = TranslationInput(
        source_text="Test",
        source_lang="Hebrew",
        target_lang="English",
        translation_goal="Legal",
        target_audience="Lawyers",
        enabled_experts=["Literal", "Editor"],
        target_length="Concise",
        quality_threshold=7,
        max_iterations=2,
    )
    assert inp.enabled_experts == ["Literal", "Editor"]
    assert inp.target_length == "Concise"
    assert inp.max_iterations == 2


def test_translation_result_creation():
    result = TranslationResult(
        source_text="Hello",
        literal_translation="שלום",
        edited_translation="שלום",
        sme_translation="שלום",
        final_translation="שלום",
    )
    assert result.final_translation == "שלום"
    assert result.iterations_used == 1
    assert result.critic_scores == []
    assert result.critic_feedback == []


def test_translation_result_with_critic():
    result = TranslationResult(
        source_text="Hello",
        literal_translation="שלום",
        edited_translation="שלום",
        sme_translation="שלום",
        final_translation="שלום",
        iterations_used=2,
        critic_scores=[6, 9],
        critic_feedback=["Fix terminology", "Good"],
    )
    assert result.iterations_used == 2
    assert result.critic_scores == [6, 9]


def test_parse_critic_response_valid():
    response = "SCORE: 8\nFEEDBACK: The terminology is slightly off."
    score, feedback = _parse_critic_response(response)
    assert score == 8
    assert "terminology" in feedback


def test_parse_critic_response_perfect():
    response = "SCORE: 10\nFEEDBACK: Excellent translation, no issues."
    score, feedback = _parse_critic_response(response)
    assert score == 10


def test_parse_critic_response_malformed():
    response = "This is not the right format at all."
    score, feedback = _parse_critic_response(response)
    assert score == 1  # no SCORE: found → 0, clamped to min 1
    assert len(feedback) > 0


def test_parse_critic_response_clamps():
    response = "SCORE: 15\nFEEDBACK: Impossible score."
    score, _ = _parse_critic_response(response)
    assert score == 10  # clamped to max
