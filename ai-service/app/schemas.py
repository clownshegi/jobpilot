from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, SecretStr, field_validator


class Vacancy(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    company: str | None = Field(default=None, max_length=255)
    description: str = Field(default="", max_length=50_000)

    def as_text(self) -> str:
        """The text that gets embedded and searched for skills."""
        header = f"{self.title} at {self.company}" if self.company else self.title
        return f"{header}\n\n{self.description}".strip()


class EmbedVacancyResponse(BaseModel):
    vacancy_id: int
    model: str
    dimensions: int
    status: Literal["created", "updated", "unchanged"]


class MatchRequest(BaseModel):
    cv: str = Field(min_length=50, max_length=50_000, description="CV as plain text.")
    vacancy: Vacancy
    vacancy_id: int | None = Field(
        default=None, description="Laravel's id; when given, the stored embedding is reused or refreshed."
    )


class SkillsBreakdown(BaseModel):
    matched_required: list[str]
    missing_required: list[str]
    matched_optional: list[str]
    missing_optional: list[str]


class MatchResponse(BaseModel):
    score: int = Field(ge=0, le=100)
    verdict: Literal["strong", "partial", "weak"]
    similarity: float
    semantic: float
    skill_coverage: float | None
    skills: SkillsBreakdown
    explanation: list[str]
    model: str


class RankRequest(BaseModel):
    cv: str = Field(min_length=50, max_length=50_000)
    vacancy_ids: list[int] = Field(min_length=1, max_length=1000, description="Vacancies the user may see.")
    limit: int = Field(default=10, ge=1, le=100)


class RankedVacancy(BaseModel):
    vacancy_id: int
    similarity: float


class RankResponse(BaseModel):
    results: list[RankedVacancy]
    model: str


class LetterModel(BaseModel):
    """A user's own model and API key, used instead of the service's generator for one letter."""

    provider: Literal["openai", "anthropic"]
    model: str = Field(min_length=1, max_length=200)
    api_key: SecretStr
    # OpenAI-compatible APIs only; defaults to OpenAI. Laravel checks it points to a public host.
    base_url: HttpUrl | None = None

    @field_validator("api_key")
    @classmethod
    def _key_is_set(cls, value: SecretStr) -> SecretStr:
        if not 1 <= len(value.get_secret_value()) <= 500:
            raise ValueError("must be 1 to 500 characters")
        return value


class CoverLetterRequest(BaseModel):
    cv: str = Field(min_length=50, max_length=50_000)
    vacancy: Vacancy
    language: str = Field(default="English", max_length=40)
    generator: LetterModel | None = None


class CoverLetterResponse(BaseModel):
    text: str
    model: str


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    database: bool
    embedding_provider: str
    generation_provider: str
    embedding_model: str
    generation_model: str
