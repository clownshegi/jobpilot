from contextlib import AsyncExitStack
from typing import Literal

import httpx

from app.config import Settings, secret
from app.providers.anthropic import API_VERSION, AnthropicGenerator
from app.providers.base import Embedder, TextGenerator
from app.providers.fake import HashingEmbedder, TemplateGenerator
from app.providers.ollama import OllamaEmbedder, OllamaGenerator
from app.providers.openai import OpenAIEmbedder, OpenAIGenerator

HostedProvider = Literal["openai", "anthropic"]


def build_embedder(settings: Settings, stack: AsyncExitStack) -> Embedder:
    """The embedder chosen by AI_EMBEDDING_PROVIDER. Its HTTP client closes with the stack."""
    match settings.embedding_provider:
        case "fake":
            return HashingEmbedder(settings.embedding_dimensions)
        case "openai":
            return OpenAIEmbedder(
                _client(
                    stack,
                    settings.openai_base_url,
                    _bearer(secret(settings.openai_api_key)),
                    settings.request_timeout,
                ),
                settings.embedding_model,
                settings.embedding_dimensions,
                request_dimensions=settings.openai_request_dimensions,
            )
        case "ollama":
            return OllamaEmbedder(
                _client(stack, settings.ollama_url, {}, settings.request_timeout),
                settings.embedding_model,
                settings.embedding_dimensions,
            )


def build_generator(settings: Settings, stack: AsyncExitStack) -> TextGenerator:
    """The text generator chosen by AI_GENERATION_PROVIDER. Its HTTP client closes with the stack."""
    match settings.generation_provider:
        case "fake":
            return TemplateGenerator()
        case "ollama":
            client = _client(stack, settings.ollama_url, {}, settings.request_timeout)
            return OllamaGenerator(client, settings.generation_model)
        case "openai":
            key, base_url = secret(settings.openai_api_key), settings.openai_base_url
        case "anthropic":
            key, base_url = secret(settings.anthropic_api_key), settings.anthropic_base_url
    return hosted_generator(
        settings.generation_provider,
        settings.generation_model,
        key,
        base_url,
        settings.request_timeout,
        stack,
    )


def hosted_generator(
    provider: HostedProvider,
    model: str,
    api_key: str | None,
    base_url: str,
    timeout: float,
    stack: AsyncExitStack,
) -> TextGenerator:
    """A generator for a hosted API from explicit values: the service's settings or a user's own key."""
    if provider == "anthropic":
        headers = {"x-api-key": api_key or "", "anthropic-version": API_VERSION}
        return AnthropicGenerator(_client(stack, base_url, headers, timeout), model)
    return OpenAIGenerator(_client(stack, base_url, _bearer(api_key), timeout), model)


def _bearer(key: str | None) -> dict[str, str]:
    # Local OpenAI-compatible servers (LM Studio, vLLM) usually need no key.
    return {"Authorization": f"Bearer {key}"} if key else {}


def _client(
    stack: AsyncExitStack, base_url: str, headers: dict[str, str], timeout: float
) -> httpx.AsyncClient:
    client = httpx.AsyncClient(base_url=base_url.rstrip("/"), headers=headers, timeout=timeout)
    stack.push_async_callback(client.aclose)
    return client
