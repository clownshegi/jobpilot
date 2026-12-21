from contextlib import AsyncExitStack

import httpx

from app.config import Settings, secret
from app.providers.anthropic import API_VERSION, AnthropicGenerator
from app.providers.base import Embedder, TextGenerator
from app.providers.fake import HashingEmbedder, TemplateGenerator
from app.providers.ollama import OllamaEmbedder, OllamaGenerator
from app.providers.openai import OpenAIEmbedder, OpenAIGenerator


def build_embedder(settings: Settings, stack: AsyncExitStack) -> Embedder:
    """The embedder chosen by AI_EMBEDDING_PROVIDER. Its HTTP client closes with the stack."""
    match settings.embedding_provider:
        case "fake":
            return HashingEmbedder(settings.embedding_dimensions)
        case "openai":
            return OpenAIEmbedder(
                _openai(settings, stack),
                settings.embedding_model,
                settings.embedding_dimensions,
                request_dimensions=settings.openai_request_dimensions,
            )
        case "ollama":
            return OllamaEmbedder(
                _ollama(settings, stack), settings.embedding_model, settings.embedding_dimensions
            )


def build_generator(settings: Settings, stack: AsyncExitStack) -> TextGenerator:
    """The text generator chosen by AI_GENERATION_PROVIDER. Its HTTP client closes with the stack."""
    match settings.generation_provider:
        case "fake":
            return TemplateGenerator()
        case "openai":
            return OpenAIGenerator(_openai(settings, stack), settings.generation_model)
        case "anthropic":
            headers = {
                "x-api-key": secret(settings.anthropic_api_key) or "",
                "anthropic-version": API_VERSION,
            }
            client = _client(stack, settings, settings.anthropic_base_url, headers)
            return AnthropicGenerator(client, settings.generation_model)
        case "ollama":
            return OllamaGenerator(_ollama(settings, stack), settings.generation_model)


def _ollama(settings: Settings, stack: AsyncExitStack) -> httpx.AsyncClient:
    return _client(stack, settings, settings.ollama_url)


def _openai(settings: Settings, stack: AsyncExitStack) -> httpx.AsyncClient:
    key = secret(settings.openai_api_key)
    # Local OpenAI-compatible servers (LM Studio, vLLM) usually need no key.
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    return _client(stack, settings, settings.openai_base_url.rstrip("/"), headers)


def _client(
    stack: AsyncExitStack, settings: Settings, base_url: str, headers: dict[str, str] | None = None
) -> httpx.AsyncClient:
    client = httpx.AsyncClient(base_url=base_url, headers=headers, timeout=settings.request_timeout)
    stack.push_async_callback(client.aclose)
    return client
