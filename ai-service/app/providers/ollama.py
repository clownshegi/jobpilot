import re
from collections.abc import Mapping

import httpx

from app.providers.base import EmbeddingKind, ProviderError

# nomic-embed-text was trained with task prefixes and scores noticeably worse without them.
_NOMIC_PREFIXES: dict[EmbeddingKind, str] = {"document": "search_document: ", "query": "search_query: "}
_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)
_MAX_INPUT_CHARS = 20_000


class OllamaEmbedder:
    def __init__(self, http: httpx.AsyncClient, model: str, dimensions: int) -> None:
        self._http = http
        self.model = model
        self.dimensions = dimensions

    async def embed(self, texts: list[str], kind: EmbeddingKind) -> list[list[float]]:
        prefix = _NOMIC_PREFIXES[kind] if self.model.startswith("nomic-embed") else ""
        payload = {
            "model": self.model,
            "input": [prefix + text[:_MAX_INPUT_CHARS] for text in texts],
            "options": {"num_ctx": 8192},
        }
        data = await _post(self._http, "/api/embed", payload)

        embeddings = data.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            raise ProviderError("Ollama returned an unexpected embeddings payload.")
        if any(len(vector) != self.dimensions for vector in embeddings):
            raise ProviderError(
                f"{self.model} returned vectors of the wrong size; expected {self.dimensions} dimensions."
            )
        return [[float(value) for value in vector] for vector in embeddings]


class OllamaGenerator:
    def __init__(self, http: httpx.AsyncClient, model: str) -> None:
        self._http = http
        self.model = model

    async def generate(self, system: str, prompt: str) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "stream": False,
            "options": {"temperature": 0.6},
        }
        data = await _post(self._http, "/api/chat", payload)

        message = data.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("Ollama returned an empty answer.")
        # Reasoning models may inline their chain of thought; the caller only wants the answer.
        return _THINK_BLOCK.sub("", content).strip()


async def _post(http: httpx.AsyncClient, path: str, payload: Mapping[str, object]) -> dict[str, object]:
    try:
        response = await http.post(path, json=payload)
    except httpx.HTTPError as exception:
        raise ProviderError(f"Ollama is unreachable: {exception}") from exception

    if response.status_code != 200:
        raise ProviderError(f"Ollama error {response.status_code}: {response.text[:200]}")

    data = response.json()
    if not isinstance(data, dict):
        raise ProviderError("Ollama returned an unexpected payload.")
    return data
