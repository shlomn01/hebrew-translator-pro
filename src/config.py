from __future__ import annotations

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8")

    ANTHROPIC_API_KEY: str = ""
    GOOGLE_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_PROVIDER: str = ""  # "", "anthropic", "google", "openai", or "ollama" (empty = auto-detect)
    MODEL_NAME: str = ""  # empty = use provider-specific default
    MODEL_TEMPERATURE: float = 0.3
    MODEL_MAX_TOKENS: int = 4096
    CHUNK_SIZE: int = 1500
    CHUNK_OVERLAP: int = 200
    QUALITY_THRESHOLD: int = 9
    MAX_ITERATIONS: int = 3
    TARGET_LENGTH: str = "Original"  # "Concise", "Original", or "Detailed"

    @property
    def available_providers(self) -> list[str]:
        """Return list of providers that have an API key configured (+ Ollama always)."""
        providers: list[str] = ["ollama"]
        if self.OPENAI_API_KEY:
            providers.append("openai")
        if self.GOOGLE_API_KEY:
            providers.append("google")
        if self.ANTHROPIC_API_KEY:
            providers.append("anthropic")
        return providers

    @property
    def active_provider(self) -> str:
        """Return the active LLM provider based on config and available keys."""
        if self.LLM_PROVIDER in ("anthropic", "google", "openai", "ollama"):
            return self.LLM_PROVIDER
        # Auto-detect: prefer Ollama (free/local), then OpenAI, Google, Anthropic
        if self.OPENAI_API_KEY:
            return "openai"
        if self.GOOGLE_API_KEY:
            return "google"
        if self.ANTHROPIC_API_KEY:
            return "anthropic"
        return "ollama"

    @property
    def active_model_name(self) -> str:
        """Return the model name, using provider-specific default if empty."""
        if self.MODEL_NAME:
            return self.MODEL_NAME
        defaults = {
            "ollama": "qwen2.5",
            "openai": "gpt-4o-mini",
            "google": "gemini-2.0-flash",
            "anthropic": "claude-sonnet-4-5-20250929",
        }
        return defaults.get(self.active_provider, "claude-sonnet-4-5-20250929")


settings = Settings()
