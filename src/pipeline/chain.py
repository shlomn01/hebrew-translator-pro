from __future__ import annotations

import re

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda

from src.config import settings
from src.pipeline.models import TranslationInput, TranslationResult
from src.pipeline.prompts import (
    AUDIENCE_ADAPTOR_PROMPT,
    CRITIC_PROMPT,
    EDITOR_PROMPT,
    LITERAL_TRANSLATOR_PROMPT,
    SME_PROMPT,
)


def _build_model(provider: str = "") -> BaseChatModel:
    """Build the LLM instance for the given provider.

    Args:
        provider: "anthropic", "google", "openai", or "" (use settings.active_provider).
    """
    provider = provider or settings.active_provider

    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=settings.model_name_for(provider),
            base_url=settings.OLLAMA_BASE_URL,
            temperature=settings.MODEL_TEMPERATURE,
            num_predict=settings.MODEL_MAX_TOKENS,
        )

    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=settings.model_name_for(provider),
            api_key=settings.OPENAI_API_KEY,
            temperature=settings.MODEL_TEMPERATURE,
            max_tokens=settings.MODEL_MAX_TOKENS,
        )

    if provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=settings.model_name_for(provider),
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=settings.MODEL_TEMPERATURE,
            max_output_tokens=settings.MODEL_MAX_TOKENS,
        )

    # Default: Anthropic
    from langchain_anthropic import ChatAnthropic

    return ChatAnthropic(
        model=settings.model_name_for(provider),
        api_key=settings.ANTHROPIC_API_KEY,
        temperature=settings.MODEL_TEMPERATURE,
        max_tokens=settings.MODEL_MAX_TOKENS,
    )


def _parse_critic_response(response: str) -> tuple[int, str]:
    """Parse the Critic's SCORE: / FEEDBACK: response.

    Returns (score, feedback). Defaults to (0, raw_response) if parsing fails.
    """
    score_match = re.search(r"SCORE:\s*(\d+)", response)
    feedback_match = re.search(
        r"FEEDBACK:\s*(.+)", response, re.DOTALL
    )

    score = int(score_match.group(1)) if score_match else 0
    score = max(1, min(10, score))  # clamp to 1-10
    feedback = feedback_match.group(1).strip() if feedback_match else response.strip()

    return score, feedback


def _run_experts(
    base: dict,
    enabled: list[str],
    stage_1,
    stage_2,
    stage_3,
    stage_4,
) -> dict:
    """Run the enabled expert stages, returning intermediate outputs."""
    literal = stage_1.invoke(base)
    current = literal

    edited = ""
    if "Editor" in enabled:
        edited = stage_2.invoke({**base, "literal_translation": current})
        current = edited

    sme_reviewed = ""
    if "SME" in enabled:
        sme_reviewed = stage_3.invoke({**base, "edited_translation": current})
        current = sme_reviewed

    final = current
    if "Audience Adaptor" in enabled:
        final = stage_4.invoke({**base, "sme_translation": current})

    return {
        "literal_translation": literal,
        "edited_translation": edited,
        "sme_translation": sme_reviewed,
        "final_translation": final,
    }


def build_translation_chain(provider: str = "") -> RunnableLambda:
    """Build the iterative Chain of Experts + Critic pipeline.

    After experts run, the Critic scores the result. If the score is
    below the quality threshold, experts re-run with the Critic's
    feedback (up to max_iterations times).

    Args:
        provider: "anthropic", "google", or "" (use settings.active_provider).
    """
    model = _build_model(provider)
    parser = StrOutputParser()

    stage_1 = LITERAL_TRANSLATOR_PROMPT | model | parser
    stage_2 = EDITOR_PROMPT | model | parser
    stage_3 = SME_PROMPT | model | parser
    stage_4 = AUDIENCE_ADAPTOR_PROMPT | model | parser
    critic = CRITIC_PROMPT | model | parser

    def run_pipeline(input_data: dict) -> TranslationResult:
        default_experts = ["Literal", "Editor", "SME", "Audience Adaptor"]
        enabled = input_data.get("enabled_experts", default_experts)
        threshold = int(input_data.get("quality_threshold", 9))
        max_iters = int(input_data.get("max_iterations", 3))

        base = {
            "source_text": input_data["source_text"],
            "source_lang": input_data["source_lang"],
            "target_lang": input_data["target_lang"],
            "translation_goal": input_data["translation_goal"],
            "target_audience": input_data["target_audience"],
            "target_length": input_data.get("target_length", "Original"),
            "quality_threshold": str(threshold),
            "feedback_block": "",
        }

        critic_scores = []
        critic_feedback_list = []
        outputs = {}
        iteration = 0

        while iteration < max_iters:
            iteration += 1

            # Run expert stages
            outputs = _run_experts(
                base, enabled, stage_1, stage_2, stage_3, stage_4
            )

            # Critic evaluates the final translation
            critic_response = critic.invoke({
                **base,
                "translation": outputs["final_translation"],
            })
            score, feedback = _parse_critic_response(critic_response)
            critic_scores.append(score)
            critic_feedback_list.append(feedback)

            # If score meets threshold, we're done
            if score >= threshold:
                break

            # Otherwise, inject feedback into base for the next iteration
            base["feedback_block"] = (
                f"IMPORTANT — A critic scored your previous attempt "
                f"{score}/10 and gave this feedback:\n{feedback}\n"
                f"You MUST address every point raised above."
            )

        return TranslationResult(
            source_text=input_data["source_text"],
            literal_translation=outputs.get("literal_translation", ""),
            edited_translation=outputs.get("edited_translation", ""),
            sme_translation=outputs.get("sme_translation", ""),
            final_translation=outputs.get("final_translation", ""),
            iterations_used=iteration,
            critic_scores=critic_scores,
            critic_feedback=critic_feedback_list,
        )

    return RunnableLambda(run_pipeline)


def translate_chunk(
    chunk: str, input_meta: TranslationInput, provider: str = ""
) -> TranslationResult:
    """Translate a single text chunk through the iterative pipeline.

    Args:
        chunk: The source text chunk to translate.
        input_meta: Translation settings (languages, goal, audience).
        provider: "anthropic", "google", or "" (use settings.active_provider).

    Returns:
        TranslationResult with all outputs, critic scores, and iteration count.
    """
    chain = build_translation_chain(provider)
    return chain.invoke({
        "source_text": chunk,
        "source_lang": input_meta.source_lang,
        "target_lang": input_meta.target_lang,
        "translation_goal": input_meta.translation_goal,
        "target_audience": input_meta.target_audience,
        "enabled_experts": input_meta.enabled_experts,
        "target_length": input_meta.target_length,
        "quality_threshold": input_meta.quality_threshold,
        "max_iterations": input_meta.max_iterations,
    })
