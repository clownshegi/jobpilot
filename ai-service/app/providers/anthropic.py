"""Anthropic's Messages API (Claude models). Anthropic has no embeddings API, so this only writes text."""

import httpx

from app.providers.base import ProviderError
from app.providers.http import post_json

API_VERSION = "2023-06-01"


class AnthropicGenerator:
    def __init__(self, http: httpx.AsyncClient, model: str, max_tokens: int = 1024) -> None:
        self._http = http
        self.model = model
        self._max_tokens = max_tokens

    async def generate(self, system: str, prompt: str) -> str:
        payload = {
            "model": self.model,
            "max_tokens": self._max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }
        data = await post_json(self._http, "/v1/messages", payload, "Anthropic API")

        blocks = data.get("content")
        text = "".join(
            block["text"]
            for block in (blocks if isinstance(blocks, list) else [])
            if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)
        ).strip()
        if not text:
            raise ProviderError(f"{self.model} returned an empty answer.")
        return text
