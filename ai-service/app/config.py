from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

OPENAI_URL = "https://api.openai.com/v1"
ANTHROPIC_URL = "https://api.anthropic.com"

EmbeddingProvider = Literal["ollama", "openai", "fake"]
GenerationProvider = Literal["ollama", "openai", "anthropic", "fake"]


class Settings(BaseSettings):
    """Configuration from AI_* environment variables (or ai-service/.env)."""

    model_config = SettingsConfigDict(env_prefix="AI_", env_file=".env", extra="ignore")

    database_url: str = "postgresql://jobpilot:secret@127.0.0.1:5432/jobpilot"
    # The service owns its own schema, so Laravel migrations never touch its tables.
    db_schema: str = "ai"

    # When set, every request except /health must send "Authorization: Bearer <token>".
    api_token: SecretStr | None = None

    # Embeddings and text can come from different places, e.g. local embeddings and a hosted LLM.
    # "fake" runs offline models: a hashing embedder and a template letter (tests, the eval baseline).
    embedding_provider: EmbeddingProvider = "ollama"
    generation_provider: GenerationProvider = "ollama"
    embedding_model: str = "nomic-embed-text"
    # Size of the stored vectors. Changing the embedding model usually changes it too.
    embedding_dimensions: int = 768
    generation_model: str = "qwen2.5:14b"
    request_timeout: float = 180.0

    ollama_url: str = "http://127.0.0.1:11434"

    # Any OpenAI-compatible API: OpenAI, OpenRouter, Groq, an API gateway, LM Studio...
    openai_base_url: str = OPENAI_URL
    openai_api_key: SecretStr | None = None
    # Send "dimensions" with embedding requests (text-embedding-3-* supports it). Turn off for
    # APIs that reject the field, and set AI_EMBEDDING_DIMENSIONS to the model's own size instead.
    openai_request_dimensions: bool = True

    anthropic_base_url: str = ANTHROPIC_URL
    anthropic_api_key: SecretStr | None = None

    # Match score = semantic_weight * semantic + (1 - semantic_weight) * skill coverage.
    # Cosine similarity is rescaled from [similarity_floor, similarity_ceiling] to [0, 1]. With
    # nomic-embed-text even unrelated CVs and vacancies score about 0.63, so the floor is high.
    # Values are tuned for nomic-embed-text with eval/evaluate.py, see eval/RESULTS.md.
    semantic_weight: float = 0.6
    similarity_floor: float = 0.62
    similarity_ceiling: float = 0.80

    @model_validator(mode="after")
    def _require_keys(self) -> "Settings":
        if self.generation_provider == "anthropic" and not secret(self.anthropic_api_key):
            raise ValueError("AI_ANTHROPIC_API_KEY is required when AI_GENERATION_PROVIDER=anthropic.")
        return self


def secret(value: SecretStr | None) -> str | None:
    """The secret's value, or None when it is unset or empty (``AI_OPENAI_API_KEY=`` in .env)."""
    return (value.get_secret_value() or None) if value else None


@lru_cache
def get_settings() -> Settings:
    return Settings()
