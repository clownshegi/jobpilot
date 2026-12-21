from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import api
from app.config import Settings, get_settings
from app.db import create_pool, ensure_schema
from app.matching.scorer import ScoringConfig
from app.providers.base import Embedder, ProviderError, TextGenerator
from app.providers.factory import build_embedder, build_generator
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

            app.state.settings = settings
            app.state.pool = pool
            app.state.service = MatchingService(
                embedder or build_embedder(settings, stack),
                generator or build_generator(settings, stack),
                VacancyEmbeddings(pool, settings.db_schema),
                ScoringConfig(
                    settings.semantic_weight, settings.similarity_floor, settings.similarity_ceiling
                ),
            )
            yield

    app = FastAPI(
        title="JobPilot AI service",
        version="0.2.0",
        summary="Vacancy embeddings, CV matching and cover letters for JobPilot.",
        lifespan=lifespan,
    )
    app.include_router(api.public)
    app.include_router(api.router)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exception: RequestValidationError) -> JSONResponse:
        # FastAPI echoes the offending input by default; requests may carry an API key, so don't.
        errors = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exception.errors()]
        return JSONResponse({"detail": errors}, status_code=422)

    @app.exception_handler(ProviderError)
    async def provider_unavailable(request: Request, exception: ProviderError) -> JSONResponse:
        return JSONResponse({"detail": str(exception)}, status_code=503)

    return app


app = create_app()
