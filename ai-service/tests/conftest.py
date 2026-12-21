import asyncio
import os
from collections.abc import AsyncIterator

import httpx
import psycopg
import pytest
from psycopg import sql

from app.config import Settings
from app.main import create_app
from app.providers.fake import HashingEmbedder, TemplateGenerator

TEST_SCHEMA = "ai_test"
DATABASE_URL = os.environ.get(
    "AI_TEST_DATABASE_URL", "postgresql://jobpilot:secret@127.0.0.1:5432/jobpilot_testing"
)
TOKEN = "test-token"


def pytest_asyncio_loop_factories(config: pytest.Config, item: pytest.Item) -> dict[str, object]:
    # Psycopg's async driver needs a selector loop (Windows defaults to Proactor).
    return {"selector": asyncio.SelectorEventLoop}


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings(
        database_url=DATABASE_URL,
        db_schema=TEST_SCHEMA,
        api_token=TOKEN,
        embedding_provider="fake",
        generation_provider="fake",
        embedding_dimensions=256,
        _env_file=None,
    )


@pytest.fixture(scope="session")
async def app_client(settings: Settings) -> AsyncIterator[httpx.AsyncClient]:
    async with await psycopg.AsyncConnection.connect(DATABASE_URL, autocommit=True) as conn:
        await conn.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(TEST_SCHEMA)))

    app = create_app(settings, HashingEmbedder(settings.embedding_dimensions), TemplateGenerator())
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        headers = {"Authorization": f"Bearer {TOKEN}"}
        async with httpx.AsyncClient(transport=transport, base_url="http://test", headers=headers) as client:
            yield client


@pytest.fixture
async def client(app_client: httpx.AsyncClient) -> AsyncIterator[httpx.AsyncClient]:
    async with await psycopg.AsyncConnection.connect(DATABASE_URL, autocommit=True) as conn:
        await conn.execute(sql.SQL("TRUNCATE {}").format(sql.Identifier(TEST_SCHEMA, "vacancy_embeddings")))
    yield app_client
