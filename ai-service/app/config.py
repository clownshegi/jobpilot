from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration from AI_* environment variables (or ai-service/.env)."""

    model_config = SettingsConfigDict(env_prefix="AI_", env_file=".env", extra="ignore")

    database_url: str = "postgresql://jobpilot:secret@127.0.0.1:5432/jobpilot"
    # The service owns its own schema, so Laravel migrations never touch its tables.
    db_schema: str = "ai"

    # When set, every request except /health must send "Authorization: Bearer <token>".
    api_token: SecretStr | None = None

    provider: Literal["ollama", "fake"] = "ollama"
    ollama_url: str = "http://127.0.0.1:11434"
    embedding_model: str = "nomic-embed-text"
    embedding_dimensions: int = 768
    generation_model: str = "qwen2.5:14b"
    request_timeout: float = 180.0

    # Match score = semantic_weight * semantic + (1 - semantic_weight) * skill coverage.
    # Cosine similarity is rescaled from [similarity_floor, similarity_ceiling] to [0, 1]. With
    # nomic-embed-text even unrelated CVs and vacancies score about 0.63, so the floor is high.
    # Values are tuned for nomic-embed-text with eval/evaluate.py, see eval/RESULTS.md.
    semantic_weight: float = 0.6
    similarity_floor: float = 0.62
    similarity_ceiling: float = 0.80


@lru_cache
def get_settings() -> Settings:
    return Settings()
