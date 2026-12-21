import hashlib
import re

import numpy as np

from app.providers.base import EmbeddingKind

_TOKEN = re.compile(r"[a-z0-9][a-z0-9+#.]*")


class HashingEmbedder:
    """
    Offline embedder: a bag of words hashed into a fixed-size vector (the "hashing trick").

    It only captures word overlap, not meaning, but it is deterministic and needs no model,
    so it powers the tests and serves as the lexical baseline in eval/evaluate.py.
    """

    model = "hashing-baseline"

    def __init__(self, dimensions: int = 768) -> None:
        self.dimensions = dimensions

    async def embed(self, texts: list[str], kind: EmbeddingKind) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = np.zeros(self.dimensions)
        for token in _TOKEN.findall(text.lower()):
            digest = hashlib.blake2b(token.strip(".").encode(), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "little") % self.dimensions
            vector[index] += 1.0 if digest[4] % 2 == 0 else -1.0

        norm = np.linalg.norm(vector)
        return [float(value) for value in (vector / norm if norm else vector)]


class TemplateGenerator:
    """Offline generator for tests: echoes the prompt so assertions can check what was sent."""

    model = "template"

    async def generate(self, system: str, prompt: str) -> str:
        return f"Dear hiring team,\n\n{prompt[:200]}\n\nBest regards"
