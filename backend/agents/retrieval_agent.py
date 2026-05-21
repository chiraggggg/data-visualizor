"""
Retrieval Agent
- Embeds the user query
- Queries Pinecone across relevant namespaces
- Returns top-k context chunks with scores
- Caches results in SQLite
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

import structlog

from backend.agents.base_agent import AgentState, BaseAgent
from backend.config import get_settings
from backend.llm.chatllm_client import ChatLLMClient
from backend.memory.sqlite_memory import SQLiteMemory
from backend.retrieval.pinecone_client import (
    NS_FINANCE,
    NS_GENERAL,
    NS_MATH,
    NS_PROCESS,
    NS_SCIENCE,
    PineconeClient,
)

logger = structlog.get_logger(__name__)
cfg = get_settings()

# Map query_type → namespaces to search
_NS_MAP: dict[str, list[str]] = {
    "math": [NS_MATH, NS_GENERAL],
    "process": [NS_PROCESS, NS_GENERAL],
    "data": [NS_GENERAL, NS_SCIENCE, NS_FINANCE],
    "visualization": [NS_GENERAL],
    "general": [NS_GENERAL],
}


class RetrievalAgent(BaseAgent):
    name = "retrieval_agent"

    def __init__(self, memory: SQLiteMemory | None = None) -> None:
        super().__init__()
        self._llm = ChatLLMClient()
        self._pinecone = PineconeClient()
        self._memory = memory

    async def run(self, state: AgentState) -> dict[str, Any]:
        query = state["user_query"]
        query_type = state.get("query_type", "general")

        # ── Cache check ───────────────────────────────────────────────────────
        cache_key = hashlib.md5(f"{query}:{query_type}".encode()).hexdigest()
        if self._memory:
            cached = await self._memory.get_cached(cache_key)
            if cached:
                self.logger.info("retrieval_cache_hit", query=query[:60])
                return {
                    "retrieved_context": cached,
                    "reasoning_steps": self._append_reasoning(
                        state, f"Retrieved {len(cached)} chunks from cache."
                    ),
                }

        # ── Embed query ───────────────────────────────────────────────────────
        try:
            query_vector = await self._llm.aembed_query(query)
        except Exception as exc:
            self.logger.error("embed_query_failed", error=str(exc))
            return {
                "retrieved_context": [],
                "reasoning_steps": self._append_reasoning(
                    state, f"Embedding failed: {exc}"
                ),
            }

        # ── Query namespaces ──────────────────────────────────────────────────
        namespaces = _NS_MAP.get(query_type, [NS_GENERAL])
        all_matches: list[dict[str, Any]] = []

        for ns in namespaces:
            try:
                matches = await self._pinecone.aquery(
                    vector=query_vector,
                    top_k=cfg.top_k_retrieval,
                    namespace=ns,
                )
                all_matches.extend(matches)
            except Exception as exc:
                self.logger.warning("pinecone_query_failed", ns=ns, error=str(exc))

        # Deduplicate by id, sort by score descending
        seen: set[str] = set()
        unique_matches = []
        for m in sorted(all_matches, key=lambda x: x["score"], reverse=True):
            if m["id"] not in seen:
                seen.add(m["id"])
                unique_matches.append(m)

        top_matches = unique_matches[: cfg.top_k_retrieval]

        # ── Cache result ──────────────────────────────────────────────────────
        if self._memory and top_matches:
            await self._memory.cache_result(
                query_hash=cache_key,
                query_text=query,
                result=top_matches,
                namespace=namespaces[0],
                ttl_seconds=3600,
            )

        self.logger.info(
            "retrieval_done",
            total_matches=len(top_matches),
            namespaces=namespaces,
        )

        return {
            "retrieved_context": top_matches,
            "reasoning_steps": self._append_reasoning(
                state,
                f"Retrieved {len(top_matches)} context chunks from {namespaces}.",
            ),
        }