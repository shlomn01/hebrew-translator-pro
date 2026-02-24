from __future__ import annotations

from typing import List

from pydantic import BaseModel

ALL_EXPERTS = ["Literal", "Editor", "SME", "Audience Adaptor"]


class TranslationInput(BaseModel):
    """Input for the translation pipeline."""

    source_text: str
    source_lang: str  # "Hebrew" or "English"
    target_lang: str  # "Hebrew" or "English"
    translation_goal: str
    target_audience: str
    enabled_experts: List[str] = list(ALL_EXPERTS)
    target_length: str = "Original"  # "Concise", "Original", or "Detailed"
    quality_threshold: int = 9  # 1-10, score the Critic must meet
    max_iterations: int = 3  # max expert re-runs if Critic rejects


class TranslationResult(BaseModel):
    """Output from the iterative translation pipeline."""

    source_text: str
    literal_translation: str
    edited_translation: str
    sme_translation: str
    final_translation: str
    iterations_used: int = 1
    critic_scores: List[int] = []
    critic_feedback: List[str] = []
