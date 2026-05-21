"""
Pinecone v9 client — single index + namespace strategy for free tier.

Namespace convention:
  general        → default / catch-all
  math           → mathematical content
  science        → science / research
  finance        → financial data
  process        → workflows / BPMN
  web:<hash>     → dynamically ingested web pages
"""

from __future__ import annotations

import hashlib
import uuid
from typing import Any

import structlog
from pinecone import Pinecone, ServerlessSpec
from pinecone.pinecone_asyncio import PineconeAsyncio

from backend.config import Settings, get_settings

logger = structlog.get_logger(__name__)

# ── Namespace constants ───────────────────────────────────────────────────────
NS_GENERAL = "general"
NS_MATH = "math"
NS_SCIENCE = "science"
NS_FINANCE = "finance"
NS_PROCESS = "process"


def web_namespace(url: str) -> str:
    """Deterministic namespace for a crawled URL."""
    return f"web:{hashlib.md5(url.encode()).hexdigest()[:8]}"


class PineconeClient:
    """
    Wraps Pinecone v9 SDK.
    - Uses a single index with namespaces (free-tier compatible).
    - Provides upsert, query, and delete helpers.
    - Async methods use AsyncPinecone for non-blocking I/O.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self._cfg = settings or get_settings()

        self._pc = Pinecone(api_key=self._cfg.pinecone_api_key)
        self._apc = PineconeAsyncio(api_key=self._cfg.pinecone_api_key)

        self._index_name = self._cfg.pinecone_index_name
        self._dimension = self._cfg.chatllm_embed_dimension

        self._ensure_index()
        self._index = self._pc.Index(name=self._index_name)
        self._host = self._index._config.host

    # ── Index bootstrap ───────────────────────────────────────────────────────

    def _ensure_index(self) -> None:
        """Create the index if it doesn't exist yet."""
        existing = self._pc.list_indexes().names()
        if self._index_name not in existing:
            logger.info("creating_pinecone_index", name=self._index_name)
            self._pc.create_index(
                name=self._index_name,
                dimension=self._dimension,
                metric="cosine",
                spec=ServerlessSpec(
                    cloud=self._cfg.pinecone_cloud,
                    region=self._cfg.pinecone_region,
                ),
            )
            logger.info("pinecone_index_created", name=self._index_name)
        else:
            logger.debug("pinecone_index_exists", name=self._index_name)

    # ── Upsert ────────────────────────────────────────────────────────────────

    def upsert(
        self,
        vectors: list[list[float]],
        texts: list[str],
        metadatas: list[dict[str, Any]] | None = None,
        namespace: str = NS_GENERAL,
        ids: list[str] | None = None,
    ) -> int:
        """
        Upsert embeddings into the given namespace.
        Returns the number of vectors upserted.
        """
        if ids is None:
            ids = [str(uuid.uuid4()) for _ in vectors]
        if metadatas is None:
            metadatas = [{} for _ in vectors]

        records = [
            {
                "id": vid,
                "values": vec,
                "metadata": {**meta, "text": text},
            }
            for vid, vec, text, meta in zip(ids, vectors, texts, metadatas)
        ]

        self._index.upsert(vectors=records, namespace=namespace)
        logger.info("upserted", count=len(records), namespace=namespace)
        return len(records)

    async def aupsert(
        self,
        vectors: list[list[float]],
        texts: list[str],
        metadatas: list[dict[str, Any]] | None = None,
        namespace: str = NS_GENERAL,
        ids: list[str] | None = None,
    ) -> int:
        """Async upsert using AsyncPinecone."""
        if ids is None:
            ids = [str(uuid.uuid4()) for _ in vectors]
        if metadatas is None:
            metadatas = [{} for _ in vectors]

        records = [
            {
                "id": vid,
                "values": vec,
                "metadata": {**meta, "text": text},
            }
            for vid, vec, text, meta in zip(ids, vectors, texts, metadatas)
        ]

        async with self._apc as apc:
            async with apc.IndexAsyncio(host=self._host) as index:
                await index.upsert(vectors=records, namespace=namespace)

        logger.info("async_upserted", count=len(records), namespace=namespace)
        return len(records)

    # ── Query ─────────────────────────────────────────────────────────────────

    def query(
        self,
        vector: list[float],
        top_k: int | None = None,
        namespace: str = NS_GENERAL,
        filter: dict[str, Any] | None = None,
        include_metadata: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Query the index. Returns list of matches with id, score, and metadata.
        """
        k = top_k or self._cfg.top_k_retrieval
        result = self._index.query(
            vector=vector,
            top_k=k,
            namespace=namespace,
            filter=filter,
            include_metadata=include_metadata,
            include_values=False,
        )
        matches = [
            {
                "id": m.id,
                "score": m.score,
                "text": m.metadata.get("text", "") if m.metadata else "",
                "metadata": m.metadata or {},
            }
            for m in result.matches
        ]
        logger.debug("query_results", count=len(matches), namespace=namespace)
        return matches

    async def aquery(
        self,
        vector: list[float],
        top_k: int | None = None,
        namespace: str = NS_GENERAL,
        filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Async query."""
        k = top_k or self._cfg.top_k_retrieval
        async with self._apc as apc:
            async with apc.IndexAsyncio(host=self._host) as index:
                result = await index.query(
                    vector=vector,
                    top_k=k,
                    namespace=namespace,
                    filter=filter,
                    include_metadata=True,
                    include_values=False,
                )
        return [
            {
                "id": m.id,
                "score": m.score,
                "text": m.metadata.get("text", "") if m.metadata else "",
                "metadata": m.metadata or {},
            }
            for m in result.matches
        ]

    # ── Delete ────────────────────────────────────────────────────────────────

    def delete_namespace(self, namespace: str) -> None:
        """Delete all vectors in a namespace."""
        self._index.delete(delete_all=True, namespace=namespace)
        logger.info("namespace_deleted", namespace=namespace)

    def delete_by_ids(self, ids: list[str], namespace: str = NS_GENERAL) -> None:
        self._index.delete(ids=ids, namespace=namespace)

    # ── Stats ─────────────────────────────────────────────────────────────────

    def stats(self) -> dict[str, Any]:
        return self._index.describe_index_stats().to_dict()