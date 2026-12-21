from typing import Literal, Protocol

EmbeddingKind = Literal["document", "query"]
"""A vacancy is stored as a "document"; a CV searching for vacancies is a "query"."""


class ProviderError(Exception):
    """The model provider is unreachable or returned something unusable."""


class Embedder(Protocol):
    model: str
    dimensions: int

    async def embed(self, texts: list[str], kind: EmbeddingKind) -> list[list[float]]: ...


class TextGenerator(Protocol):
    model: str

    async def generate(self, system: str, prompt: str) -> str: ...
