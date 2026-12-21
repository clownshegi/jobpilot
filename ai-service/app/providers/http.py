from collections.abc import Mapping

import httpx

from app.providers.base import ProviderError


async def post_json(
    http: httpx.AsyncClient, path: str, payload: Mapping[str, object], provider: str
) -> dict[str, object]:
    """POSTs JSON and returns the JSON object answer; any failure becomes a ProviderError."""
    try:
        response = await http.post(path, json=payload)
    except httpx.HTTPError as exception:
        raise ProviderError(f"{provider} is unreachable: {exception}") from exception

    if response.status_code != 200:
        raise ProviderError(f"{provider} error {response.status_code}: {response.text[:200]}")

    data = response.json()
    if not isinstance(data, dict):
        raise ProviderError(f"{provider} returned an unexpected payload.")
    return data


def check_vectors(vectors: object, count: int, dimensions: int, model: str) -> list[list[float]]:
    """Validates an embeddings answer: one vector per input text, each of the configured size."""
    if not isinstance(vectors, list) or len(vectors) != count:
        raise ProviderError(f"{model} returned an unexpected embeddings payload.")
    if any(not isinstance(vector, list) or len(vector) != dimensions for vector in vectors):
        raise ProviderError(f"{model} returned vectors of the wrong size; expected {dimensions} dimensions.")
    return [[float(value) for value in vector] for vector in vectors]
