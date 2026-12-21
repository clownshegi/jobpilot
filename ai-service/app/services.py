import hashlib
from dataclasses import dataclass
from typing import Literal

from app.matching.scorer import MatchResult, ScoringConfig, cosine_similarity, score_match
from app.matching.skills import extract_cv_skills, extract_vacancy_skills
from app.prompts import COVER_LETTER_PROMPT, COVER_LETTER_SYSTEM
from app.providers.base import Embedder, TextGenerator
from app.repository import Neighbour, VacancyEmbeddings
from app.schemas import Vacancy


@dataclass(frozen=True)
class EmbeddedVacancy:
    embedding: list[float]
    status: Literal["created", "updated", "unchanged"]


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class MatchingService:
    def __init__(
        self,
        embedder: Embedder,
        generator: TextGenerator,
        repository: VacancyEmbeddings,
        scoring: ScoringConfig,
    ) -> None:
        self.embedder = embedder
        self.generator = generator
        self.repository = repository
        self.scoring = scoring

    async def embed_vacancy(self, vacancy_id: int, vacancy: Vacancy) -> EmbeddedVacancy:
        """Stores the vacancy's embedding; skips the model call if text and model are unchanged."""
        text = vacancy.as_text()
        digest = content_hash(text)

        stored = await self.repository.find(vacancy_id)
        if stored and stored.content_hash == digest and stored.model == self.embedder.model:
            return EmbeddedVacancy(stored.embedding, "unchanged")

        [embedding] = await self.embedder.embed([text], kind="document")
        await self.repository.save(vacancy_id, self.embedder.model, digest, embedding)
        return EmbeddedVacancy(embedding, "updated" if stored else "created")

    async def match(self, cv: str, vacancy: Vacancy, vacancy_id: int | None = None) -> MatchResult:
        [cv_embedding] = await self.embedder.embed([cv], kind="query")

        if vacancy_id is None:
            [vacancy_embedding] = await self.embedder.embed([vacancy.as_text()], kind="document")
        else:
            vacancy_embedding = (await self.embed_vacancy(vacancy_id, vacancy)).embedding

        return score_match(
            cosine_similarity(cv_embedding, vacancy_embedding),
            extract_cv_skills(cv),
            extract_vacancy_skills(vacancy.as_text()),
            self.scoring,
        )

    async def rank(self, cv: str, vacancy_ids: list[int], limit: int) -> list[Neighbour]:
        [cv_embedding] = await self.embedder.embed([cv], kind="query")
        return await self.repository.nearest(cv_embedding, vacancy_ids, limit)

    async def cover_letter(
        self, cv: str, vacancy: Vacancy, language: str, generator: TextGenerator | None = None
    ) -> str:
        """Drafts a letter with the service's model, or with the one passed in (a user's own API key)."""
        return await (generator or self.generator).generate(
            COVER_LETTER_SYSTEM.format(language=language),
            COVER_LETTER_PROMPT.format(vacancy=vacancy.as_text(), cv=cv.strip()),
        )
