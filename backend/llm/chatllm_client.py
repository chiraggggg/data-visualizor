"""
ChatLLM API client — wraps the OpenAI-compatible RouteLLM endpoint.
Provides both chat completion and embedding methods (sync + async).
"""

from __future__ import annotations

import asyncio
from typing import Any

import structlog
from openai import AsyncOpenAI, OpenAI
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from backend.config import Settings, get_settings

try:
    from sentence_transformers import SentenceTransformer
except ImportError:  # pragma: no cover
    SentenceTransformer = None

logger = structlog.get_logger(__name__)


class ChatLLMClient:
    """
    Thin wrapper around the OpenAI SDK pointed at ChatLLM's RouteLLM endpoint.
    Supports:
      - Synchronous and async chat completions
      - Synchronous and async embeddings
      - Automatic retry with exponential back-off
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self._cfg = settings or get_settings()

        self._sync_client = OpenAI(
            api_key=self._cfg.chatllm_api_key,
            base_url=self._cfg.chatllm_base_url,
        )
        self._async_client = AsyncOpenAI(
            api_key=self._cfg.chatllm_api_key,
            base_url=self._cfg.chatllm_base_url,
        )

        self._sentence_transformer = None

    def _ensure_sentence_transformer(self) -> Any:
        if self._sentence_transformer is None:
            if SentenceTransformer is None:
                raise ImportError(
                    "sentence-transformers is required for the sentence_transformers embedding provider or chatllm fallback"
                )
            self._sentence_transformer = SentenceTransformer(
                self._cfg.sentence_transformers_model
            )
        return self._sentence_transformer

    # ── Chat Completions ──────────────────────────────────────────────────────

    @retry(
        retry=retry_if_exception_type(Exception),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    def chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> str:
        """Synchronous chat completion. Returns the assistant message content."""
        response = self._sync_client.chat.completions.create(
            model=model or self._cfg.chatllm_llm_model,
            messages=messages,  # type: ignore[arg-type]
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        content = response.choices[0].message.content or ""
        logger.debug("chat_completion", tokens=response.usage)
        return content

    @retry(
        retry=retry_if_exception_type(Exception),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    async def achat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> str:
        """Async chat completion."""
        response = await self._async_client.chat.completions.create(
            model=model or self._cfg.chatllm_llm_model,
            messages=messages,  # type: ignore[arg-type]
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        content = response.choices[0].message.content or ""
        logger.debug("achat_completion", tokens=response.usage)
        return content

    async def astream_chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ):
        """Async streaming chat — yields text chunks."""
        async with await self._async_client.chat.completions.create(
            model=model or self._cfg.chatllm_llm_model,
            messages=messages,  # type: ignore[arg-type]
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        ) as stream:
            async for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta

    # ── Embeddings ────────────────────────────────────────────────────────────

    @retry(
        retry=retry_if_exception_type(Exception),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Synchronous batch embedding. Returns list of float vectors."""
        if self._cfg.embedding_provider.lower() == "sentence_transformers":
            sentence_transformer = self._ensure_sentence_transformer()
            embeddings = sentence_transformer.encode(
                texts,
                batch_size=self._cfg.sentence_transformers_batch_size,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
            return [[float(v) for v in vec] for vec in embeddings]

        try:
            response = self._sync_client.embeddings.create(
                model=self._cfg.chatllm_embed_model,
                input=texts,
            )
            return [item.embedding for item in response.data]
        except Exception as exc:
            if self._cfg.embedding_provider.lower() == "chatllm" and SentenceTransformer is not None:
                logger.warning("chatllm_embedding_failed", error=str(exc), fallback="sentence_transformers")
                sentence_transformer = self._ensure_sentence_transformer()
                embeddings = sentence_transformer.encode(
                    texts,
                    batch_size=self._cfg.sentence_transformers_batch_size,
                    convert_to_numpy=True,
                    show_progress_bar=False,
                )
                return [[float(v) for v in vec] for vec in embeddings]
            raise

    @retry(
        retry=retry_if_exception_type(Exception),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    async def aembed(self, texts: list[str]) -> list[list[float]]:
        """Async batch embedding."""
        if self._cfg.embedding_provider.lower() == "sentence_transformers":
            sentence_transformer = self._ensure_sentence_transformer()
            embeddings = await asyncio.to_thread(
                sentence_transformer.encode,
                texts,
                batch_size=self._cfg.sentence_transformers_batch_size,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
            return [list(vec) for vec in embeddings]

        try:
            response = await self._async_client.embeddings.create(
                model=self._cfg.chatllm_embed_model,
                input=texts,
            )
            return [item.embedding for item in response.data]
        except Exception as exc:
            if self._cfg.embedding_provider.lower() == "chatllm" and SentenceTransformer is not None:
                logger.warning("chatllm_async_embedding_failed", error=str(exc), fallback="sentence_transformers")
                sentence_transformer = self._ensure_sentence_transformer()
                embeddings = await asyncio.to_thread(
                    sentence_transformer.encode,
                    texts,
                    batch_size=self._cfg.sentence_transformers_batch_size,
                    convert_to_numpy=True,
                    show_progress_bar=False,
                )
                return [[float(v) for v in vec] for vec in embeddings]
            raise

    def embed_query(self, text: str) -> list[float]:
        """Convenience: embed a single query string."""
        return self.embed([text])[0]

    async def aembed_query(self, text: str) -> list[float]:
        """Async convenience: embed a single query string."""
        vectors = await self.aembed([text])
        return vectors[0]