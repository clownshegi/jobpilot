from contextlib import AsyncExitStack

import httpx
import pytest

from app import api
from app.providers.base import TextGenerator
from app.providers.fake import TemplateGenerator
from tests.data import LARAVEL_CV, LARAVEL_VACANCY, ML_CV, ML_VACANCY


async def test_health_needs_no_token(client: httpx.AsyncClient) -> None:
    response = await client.get("/health", headers={"Authorization": ""})

    assert response.status_code == 200
    assert response.json()["database"] is True


async def test_api_requires_the_token(client: httpx.AsyncClient) -> None:
    payload = {"cv": LARAVEL_CV, "vacancy": LARAVEL_VACANCY}

    assert (await client.post("/v1/match", json=payload, headers={"Authorization": ""})).status_code == 401
    wrong = {"Authorization": "Bearer nope"}
    assert (await client.post("/v1/match", json=payload, headers=wrong)).status_code == 401


async def test_vacancy_embedding_is_created_reused_and_refreshed(client: httpx.AsyncClient) -> None:
    url = "/v1/vacancies/1/embedding"

    first = await client.put(url, json=LARAVEL_VACANCY)
    again = await client.put(url, json=LARAVEL_VACANCY)
    changed = await client.put(url, json={**LARAVEL_VACANCY, "description": "Now with Kubernetes."})

    assert first.json() == {
        "vacancy_id": 1,
        "model": "hashing-baseline",
        "dimensions": 256,
        "status": "created",
    }
    assert again.json()["status"] == "unchanged"
    assert changed.json()["status"] == "updated"


async def test_deleting_an_embedding(client: httpx.AsyncClient) -> None:
    await client.put("/v1/vacancies/5/embedding", json=LARAVEL_VACANCY)

    assert (await client.delete("/v1/vacancies/5/embedding")).status_code == 204
    assert (await client.put("/v1/vacancies/5/embedding", json=LARAVEL_VACANCY)).json()["status"] == "created"


async def test_match_scores_and_explains(client: httpx.AsyncClient) -> None:
    response = await client.post("/v1/match", json={"cv": LARAVEL_CV, "vacancy": LARAVEL_VACANCY})

    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["score"] <= 100
    assert body["skills"]["matched_required"] == ["Docker", "Laravel", "PHP", "PostgreSQL", "Redis"]
    assert body["skills"]["matched_optional"] == ["Vue"]
    assert body["skills"]["missing_optional"] == ["Kubernetes"]
    assert "You cover 5 of 5 required skills." in body["explanation"]


async def test_a_fitting_cv_scores_higher_than_an_unrelated_one(client: httpx.AsyncClient) -> None:
    async def score(cv: str, vacancy: dict[str, str]) -> int:
        response = await client.post("/v1/match", json={"cv": cv, "vacancy": vacancy})
        return int(response.json()["score"])

    assert await score(LARAVEL_CV, LARAVEL_VACANCY) > await score(ML_CV, LARAVEL_VACANCY)
    assert await score(ML_CV, ML_VACANCY) > await score(LARAVEL_CV, ML_VACANCY)


async def test_match_with_vacancy_id_stores_the_embedding(client: httpx.AsyncClient) -> None:
    await client.post("/v1/match", json={"cv": LARAVEL_CV, "vacancy": LARAVEL_VACANCY, "vacancy_id": 7})

    assert (await client.put("/v1/vacancies/7/embedding", json=LARAVEL_VACANCY)).json()[
        "status"
    ] == "unchanged"


async def test_rank_orders_only_the_given_vacancies(client: httpx.AsyncClient) -> None:
    await client.put("/v1/vacancies/1/embedding", json=ML_VACANCY)
    await client.put("/v1/vacancies/2/embedding", json=LARAVEL_VACANCY)
    await client.put("/v1/vacancies/3/embedding", json=LARAVEL_VACANCY)  # another user's vacancy

    response = await client.post("/v1/rank", json={"cv": LARAVEL_CV, "vacancy_ids": [1, 2, 404]})

    ids = [item["vacancy_id"] for item in response.json()["results"]]
    assert ids == [2, 1]


async def test_cover_letter_passes_vacancy_and_cv_to_the_model(client: httpx.AsyncClient) -> None:
    response = await client.post("/v1/cover-letter", json={"cv": LARAVEL_CV, "vacancy": LARAVEL_VACANCY})

    assert response.status_code == 200
    assert response.json()["model"] == "template"
    assert "Middle Laravel Developer at Northwind Software" in response.json()["text"]


async def test_cover_letter_can_use_the_users_own_model(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[object, ...]] = []

    def fake_hosted(
        provider: str, model: str, key: str, base_url: str, timeout: float, stack: AsyncExitStack
    ) -> TextGenerator:
        calls.append((provider, model, key, base_url))
        generator = TemplateGenerator()
        generator.model = model
        return generator

    monkeypatch.setattr(api, "hosted_generator", fake_hosted)
    own = {"provider": "anthropic", "model": "claude-sonnet-5-5", "api_key": "sk-ant-user"}

    response = await client.post(
        "/v1/cover-letter", json={"cv": LARAVEL_CV, "vacancy": LARAVEL_VACANCY, "generator": own}
    )

    assert response.status_code == 200
    assert response.json()["model"] == "claude-sonnet-5-5"
    assert calls == [("anthropic", "claude-sonnet-5-5", "sk-ant-user", "https://api.anthropic.com")]


async def test_validation_errors_never_echo_an_api_key(client: httpx.AsyncClient) -> None:
    own = {"provider": "gemini", "model": "x", "api_key": "sk-very-secret"}

    response = await client.post(
        "/v1/cover-letter", json={"cv": LARAVEL_CV, "vacancy": LARAVEL_VACANCY, "generator": own}
    )

    assert response.status_code == 422
    assert "sk-very-secret" not in response.text
    assert response.json()["detail"][0]["loc"] == ["body", "generator", "provider"]


async def test_validation_errors(client: httpx.AsyncClient) -> None:
    short_cv = await client.post("/v1/match", json={"cv": "too short", "vacancy": LARAVEL_VACANCY})
    no_title = await client.post("/v1/match", json={"cv": LARAVEL_CV, "vacancy": {"description": "x"}})
    no_ids = await client.post("/v1/rank", json={"cv": LARAVEL_CV, "vacancy_ids": []})

    assert short_cv.status_code == no_title.status_code == no_ids.status_code == 422
