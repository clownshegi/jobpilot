"""Any OpenAI-compatible API: OpenAI itself, OpenRouter, Groq, Together, LM Studio, vLLM, API gateways."""

import httpx

from app.providers.base import EmbeddingKind, ProviderError
from app.providers.http import check_vectors, post_json

_MAX_INPUT_CHARS = 20_000
_NAME = "OpenAI-compatible API"


class OpenAIEmbedder:
    def __init__(
        self, http: httpx.AsyncClient, model: str, dimensions: int, request_dimensions: bool
    ) -> None:
        self._http = http
        self.model = model
        self.dimensions = dimensions
        # text-embedding-3-* can shorten vectors on request, so they fit the existing vector(N) column.
        self._request_dimensions = request_dimensions

    async def embed(self, texts: list[str], kind: EmbeddingKind) -> list[list[float]]:
        payload: dict[str, object] = {
            "model": self.model,
            "input": [text[:_MAX_INPUT_CHARS] for text in texts],
        }
        if self._request_dimensions:
            payload["dimensions"] = self.dimensions
        data = await post_json(self._http, "/embeddings", payload, _NAME)

        items = data.get("data")
        if not isinstance(items, list):
            raise ProviderError(f"{self.model} returned an unexpected embeddings payload.")
        # The API may return items out of order; "index" says which input each one belongs to.
        ordered = sorted(items, key=lambda item: item.get("index", 0) if isinstance(item, dict) else 0)
        vectors = [item.get("embedding") if isinstance(item, dict) else None for item in ordered]
        return check_vectors(vectors, len(texts), self.dimensions, self.model)


class OpenAIGenerator:
    def __init__(self, http: httpx.AsyncClient, model: str) -> None:
        self._http = http
        self.model = model

    async def generate(self, system: str, prompt: str) -> str:
        # No temperature: some models (reasoning ones) accept only the default.
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        }
        data = await post_json(self._http, "/chat/completions", payload, _NAME)

        choices = data.get("choices")
        message = choices[0].get("message") if isinstance(choices, list) and choices else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise ProviderError(f"{self.model} returned an empty answer.")
        return content.strip()
