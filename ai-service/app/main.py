from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import api
from app.config import Settings, get_settings
from app.db import create_pool, ensure_schema
from app.matching.scorer import ScoringConfig
from app.providers.base import Embedder, ProviderError, TextGenerator
from app.providers.fake import HashingEmbedder, TemplateGenerator
from app.providers.ollama import OllamaEmbedder, OllamaGenerator
from app.repository import VacancyEmbeddings
from app.services import MatchingService


def create_app(
    settings: Settings | None = None,
    embedder: Embedder | None = None,
    generator: TextGenerator | None = None,
) -> FastAPI:
    """App factory; tests pass their own settings and providers."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with AsyncExitStack() as stack:
            await ensure_schema(settings.database_url, settings.db_schema, settings.embedding_dimensions)
            pool = await create_pool(settings.database_url)
            stack.push_async_callback(pool.close)

            http = httpx.AsyncClient(base_url=settings.ollama_url, timeout=settings.request_timeout)
            stack.push_async_callback(http.aclose)

            app.state.settings = settings
            app.state.pool = pool
            app.state.service = MatchingService(
                embedder or _embedder(settings, http),
                generator or _generator(settings, http),
                VacancyEmbeddings(pool, settings.db_schema),
                ScoringConfig(
                    settings.semantic_weight, settings.similarity_floor, settings.similarity_ceiling
                ),
            )
            yield

    app = FastAPI(
        title="JobPilot AI service",
        version="0.1.0",
        summary="Vacancy embeddings, CV matching and cover letters for JobPilot.",
        lifespan=lifespan,
    )
    app.include_router(api.public)
    app.include_router(api.router)

    @app.exception_handler(ProviderError)
    async def provider_unavailable(request: Request, exception: ProviderError) -> JSONResponse:
        return JSONResponse({"detail": str(exception)}, status_code=503)

    return app


def _embedder(settings: Settings, http: httpx.AsyncClient) -> Embedder:
    if settings.provider == "fake":
        return HashingEmbedder(settings.embedding_dimensions)
    return OllamaEmbedder(http, settings.embedding_model, settings.embedding_dimensions)


def _generator(settings: Settings, http: httpx.AsyncClient) -> TextGenerator:
    if settings.provider == "fake":
        return TemplateGenerator()
    return OllamaGenerator(http, settings.generation_model)


app = create_app()
