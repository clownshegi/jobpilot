import secrets
from contextlib import AsyncExitStack
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status

from app.config import ANTHROPIC_URL, OPENAI_URL, Settings
from app.providers.factory import hosted_generator
from app.schemas import (
    CoverLetterRequest,
    CoverLetterResponse,
    EmbedVacancyResponse,
    Health,
    MatchRequest,
    MatchResponse,
    RankedVacancy,
    RankRequest,
    RankResponse,
    SkillsBreakdown,
    Vacancy,
)
from app.services import MatchingService


def get_service(request: Request) -> MatchingService:
    service: MatchingService = request.app.state.service
    return service


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def require_token(
    settings: Annotated[Settings, Depends(get_settings)],
    authorization: Annotated[str | None, Header()] = None,
) -> None:
    """Laravel authenticates with a shared bearer token; the service is never exposed to browsers."""
    if settings.api_token is None:
        return
    expected = f"Bearer {settings.api_token.get_secret_value()}"
    if authorization is None or not secrets.compare_digest(authorization, expected):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing API token.")


Service = Annotated[MatchingService, Depends(get_service)]

public = APIRouter()
router = APIRouter(prefix="/v1", dependencies=[Depends(require_token)])


@public.get("/health")
async def health(request: Request, service: Service, response: Response) -> Health:
    try:
        async with request.app.state.pool.connection() as conn:
            await conn.execute("SELECT 1")
        database = True
    except Exception:
        database = False

    if not database:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return Health(
        status="ok" if database else "degraded",
        database=database,
        embedding_provider=get_settings(request).embedding_provider,
        generation_provider=get_settings(request).generation_provider,
        embedding_model=service.embedder.model,
        generation_model=service.generator.model,
    )


@router.put("/vacancies/{vacancy_id}/embedding")
async def embed_vacancy(vacancy_id: int, vacancy: Vacancy, service: Service) -> EmbedVacancyResponse:
    """Creates or refreshes a vacancy's embedding. Cheap to call again: unchanged text is not re-embedded."""
    result = await service.embed_vacancy(vacancy_id, vacancy)
    return EmbedVacancyResponse(
        vacancy_id=vacancy_id,
        model=service.embedder.model,
        dimensions=len(result.embedding),
        status=result.status,
    )


@router.delete("/vacancies/{vacancy_id}/embedding", status_code=status.HTTP_204_NO_CONTENT)
async def delete_embedding(vacancy_id: int, service: Service) -> None:
    await service.repository.delete(vacancy_id)


@router.post("/match")
async def match(payload: MatchRequest, service: Service) -> MatchResponse:
    """Scores how well a CV fits a vacancy (0-100) and explains the score."""
    result = await service.match(payload.cv, payload.vacancy, payload.vacancy_id)
    return MatchResponse(
        score=result.score,
        verdict=result.verdict,
        similarity=result.similarity,
        semantic=result.semantic,
        skill_coverage=result.skill_coverage,
        skills=SkillsBreakdown(
            matched_required=result.matched_required,
            missing_required=result.missing_required,
            matched_optional=result.matched_optional,
            missing_optional=result.missing_optional,
        ),
        explanation=result.explanation,
        model=service.embedder.model,
    )


@router.post("/rank")
async def rank(payload: RankRequest, service: Service) -> RankResponse:
    """Orders the given (already embedded) vacancies by semantic similarity to the CV."""
    neighbours = await service.rank(payload.cv, payload.vacancy_ids, payload.limit)
    return RankResponse(
        results=[
            RankedVacancy(vacancy_id=n.vacancy_id, similarity=round(n.similarity, 4)) for n in neighbours
        ],
        model=service.embedder.model,
    )


@router.post("/cover-letter")
async def cover_letter(
    payload: CoverLetterRequest, service: Service, settings: Annotated[Settings, Depends(get_settings)]
) -> CoverLetterResponse:
    """Drafts a letter; with "generator" set, the user's own model and API key write it."""
    async with AsyncExitStack() as stack:
        generator = service.generator
        if spec := payload.generator:
            default_url = OPENAI_URL if spec.provider == "openai" else ANTHROPIC_URL
            generator = hosted_generator(
                spec.provider,
                spec.model,
                spec.api_key.get_secret_value(),
                str(spec.base_url) if spec.base_url else default_url,
                settings.request_timeout,
                stack,
            )
        text = await service.cover_letter(payload.cv, payload.vacancy, payload.language, generator)
    return CoverLetterResponse(text=text, model=generator.model)
