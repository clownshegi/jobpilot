import json

import httpx
import pytest

from app.matching.scorer import cosine_similarity
from app.providers.base import ProviderError
from app.providers.fake import HashingEmbedder
from app.providers.ollama import OllamaEmbedder, OllamaGenerator


def ollama(handler: httpx.MockTransport) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=handler, base_url="http://ollama")


async def test_ollama_embedder_sends_nomic_prefixes() -> None:
    sent: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"embeddings": [[0.1, 0.2, 0.3]]})

    embedder = OllamaEmbedder(ollama(httpx.MockTransport(handler)), "nomic-embed-text", dimensions=3)

    assert await embedder.embed(["Laravel developer"], kind="query") == [[0.1, 0.2, 0.3]]
    assert sent[0]["model"] == "nomic-embed-text"
    assert sent[0]["input"] == ["search_query: Laravel developer"]


async def test_ollama_embedder_rejects_wrong_dimensions() -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"embeddings": [[0.1, 0.2]]}))
    embedder = OllamaEmbedder(ollama(transport), "nomic-embed-text", dimensions=768)

    with pytest.raises(ProviderError, match="wrong size"):
        await embedder.embed(["text"], kind="document")


async def test_ollama_errors_become_provider_errors() -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(404, text="model not found"))

    with pytest.raises(ProviderError, match="404"):
        await OllamaGenerator(ollama(transport), "qwen2.5:14b").generate("system", "prompt")


async def test_ollama_unreachable_becomes_provider_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    with pytest.raises(ProviderError, match="unreachable"):
        await OllamaGenerator(ollama(httpx.MockTransport(handler)), "qwen2.5:14b").generate("s", "p")


async def test_ollama_generator_strips_reasoning() -> None:
    answer = {"message": {"role": "assistant", "content": "<think>plan the letter</think>\nDear team"}}
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=answer))

    assert await OllamaGenerator(ollama(transport), "qwen3:14b").generate("s", "p") == "Dear team"


async def test_hashing_embedder_is_deterministic_and_normalised() -> None:
    embedder = HashingEmbedder(dimensions=128)
    [a, b, c] = await embedder.embed(
        ["Laravel PHP developer", "PHP developer, Laravel", "Python data scientist"], kind="document"
    )

    assert a == (await embedder.embed(["Laravel PHP developer"], kind="document"))[0]
    assert cosine_similarity(a, a) == pytest.approx(1.0)
    assert cosine_similarity(a, b) > cosine_similarity(a, c)
