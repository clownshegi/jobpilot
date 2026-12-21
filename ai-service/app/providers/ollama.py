import re

import httpx

from app.providers.base import EmbeddingKind, ProviderError
from app.providers.http import check_vectors, post_json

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
        data = await post_json(self._http, "/api/embed", payload, "Ollama")
        return check_vectors(data.get("embeddings"), len(texts), self.dimensions, self.model)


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
        data = await post_json(self._http, "/api/chat", payload, "Ollama")

        message = data.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("Ollama returned an empty answer.")
        # Reasoning models may inline their chain of thought; the caller only wants the answer.
        return _THINK_BLOCK.sub("", content).strip()
