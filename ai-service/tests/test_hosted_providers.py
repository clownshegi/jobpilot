import json
from collections.abc import Mapping
from contextlib import AsyncExitStack

import httpx
import pytest
from pydantic import SecretStr, ValidationError

from app.config import Settings
from app.providers.anthropic import AnthropicGenerator
from app.providers.base import ProviderError
from app.providers.factory import build_embedder, build_generator
from app.providers.fake import HashingEmbedder
from app.providers.ollama import OllamaEmbedder
from app.providers.openai import OpenAIEmbedder, OpenAIGenerator

Sent = list[httpx.Request]


def recording(sent: Sent, answer: Mapping[str, object], base_url: str) -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return httpx.Response(200, json=answer)

    return httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url=base_url)


async def test_openai_embedder_asks_for_the_stored_size_and_keeps_input_order() -> None:
    sent: Sent = []
    answer = {"data": [{"index": 1, "embedding": [0.0, 1.0]}, {"index": 0, "embedding": [1.0, 0.0]}]}
    http = recording(sent, answer, "https://api.openai.com/v1")
    embedder = OpenAIEmbedder(http, "text-embedding-3-small", dimensions=2, request_dimensions=True)

    assert await embedder.embed(["first", "second"], kind="document") == [[1.0, 0.0], [0.0, 1.0]]
    assert sent[0].url == "https://api.openai.com/v1/embeddings"
    assert json.loads(sent[0].content) == {
        "model": "text-embedding-3-small",
        "input": ["first", "second"],
        "dimensions": 2,
    }


async def test_openai_embedder_can_skip_the_dimensions_field() -> None:
    sent: Sent = []
    http = recording(sent, {"data": [{"index": 0, "embedding": [0.5, 0.5]}]}, "http://gateway/v1")
    embedder = OpenAIEmbedder(http, "some-embedder", dimensions=2, request_dimensions=False)

    await embedder.embed(["text"], kind="query")

    assert "dimensions" not in json.loads(sent[0].content)


async def test_openai_embedder_rejects_wrong_dimensions() -> None:
    http = recording([], {"data": [{"index": 0, "embedding": [0.1, 0.2, 0.3]}]}, "http://gateway/v1")
    embedder = OpenAIEmbedder(http, "some-embedder", dimensions=768, request_dimensions=False)

    with pytest.raises(ProviderError, match="wrong size"):
        await embedder.embed(["text"], kind="document")


async def test_openai_generator_sends_system_and_user_messages() -> None:
    sent: Sent = []
    answer = {"choices": [{"message": {"role": "assistant", "content": "  Dear team,\nHello.  "}}]}
    generator = OpenAIGenerator(recording(sent, answer, "http://gateway/v1"), "gpt-4o-mini")

    assert await generator.generate("Be brief.", "Write a letter.") == "Dear team,\nHello."
    body = json.loads(sent[0].content)
    assert sent[0].url == "http://gateway/v1/chat/completions"
    assert body["model"] == "gpt-4o-mini"
    assert body["messages"] == [
        {"role": "system", "content": "Be brief."},
        {"role": "user", "content": "Write a letter."},
    ]


async def test_openai_errors_become_provider_errors() -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(401, json={"error": "invalid key"}))
    http = httpx.AsyncClient(transport=transport, base_url="http://gateway/v1")

    with pytest.raises(ProviderError, match="401"):
        await OpenAIGenerator(http, "gpt-4o-mini").generate("s", "p")


async def test_anthropic_generator_uses_the_messages_api() -> None:
    sent: Sent = []
    answer = {
        "content": [{"type": "text", "text": "Dear team,"}, {"type": "text", "text": "\nHello."}],
        "stop_reason": "end_turn",
    }
    generator = AnthropicGenerator(recording(sent, answer, "https://api.anthropic.com"), "claude-sonnet-5-5")

    assert await generator.generate("Be brief.", "Write a letter.") == "Dear team,\nHello."
    body = json.loads(sent[0].content)
    assert sent[0].url == "https://api.anthropic.com/v1/messages"
    assert body["system"] == "Be brief."
    assert body["messages"] == [{"role": "user", "content": "Write a letter."}]
    assert body["max_tokens"] > 0


async def test_anthropic_empty_answer_is_an_error() -> None:
    http = recording([], {"content": []}, "https://api.anthropic.com")

    with pytest.raises(ProviderError, match="empty"):
        await AnthropicGenerator(http, "claude-sonnet-5-5").generate("s", "p")


def settings(**overrides: object) -> Settings:
    return Settings.model_validate({"_env_file": None, **overrides})


async def test_providers_are_chosen_separately_for_embeddings_and_text() -> None:
    config = settings(
        embedding_provider="ollama",
        generation_provider="anthropic",
        anthropic_api_key=SecretStr("sk-ant-test"),
        generation_model="claude-sonnet-5-5",
    )
    async with AsyncExitStack() as stack:
        embedder = build_embedder(config, stack)
        generator = build_generator(config, stack)

        assert isinstance(embedder, OllamaEmbedder)
        assert isinstance(generator, AnthropicGenerator)
        assert generator.model == "claude-sonnet-5-5"
        assert generator._http.headers["x-api-key"] == "sk-ant-test"
        assert generator._http.headers["anthropic-version"] == "2023-06-01"


async def test_openai_key_is_sent_as_a_bearer_token_when_set() -> None:
    async with AsyncExitStack() as stack:
        with_key = build_generator(
            settings(generation_provider="openai", openai_api_key=SecretStr("sk-test")), stack
        )
        local = build_generator(
            settings(
                generation_provider="openai",
                openai_api_key=SecretStr(""),
                openai_base_url="http://lm:1234/v1",
            ),
            stack,
        )
        offline = build_embedder(settings(embedding_provider="fake", embedding_dimensions=8), stack)

        assert isinstance(with_key, OpenAIGenerator) and isinstance(local, OpenAIGenerator)
        assert with_key._http.headers["Authorization"] == "Bearer sk-test"
        assert "Authorization" not in local._http.headers
        assert isinstance(offline, HashingEmbedder)


def test_anthropic_needs_a_key() -> None:
    with pytest.raises(ValidationError, match="AI_ANTHROPIC_API_KEY"):
        settings(generation_provider="anthropic", anthropic_api_key=SecretStr(""))
