"""
Embedding Agent
- Chunks crawled web content using RecursiveCharacterTextSplitter
- Embeds chunks via ChatLLM embeddings API
- Upserts into Pinecone under the correct namespace
"""

from __future__ import annotations

import hashlib
from typing import Any

import structlog
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.agents.base_agent import AgentState, BaseAgent
from backend.config import get_settings
from backend.llm.chatllm_client import ChatLLMClient
from backend.retrieval.pinecone_client import PineconeClient, web_namespace

logger = structlog.get_logger(__name__)
cfg = get_settings()


class EmbeddingAgent(BaseAgent):
    name = "embedding_agent"

    def __init__(self) -> None:
        super().__init__()
        self._llm = ChatLLMClient()
        self._pinecone = PineconeClient()
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=cfg.chunk_size,
            chunk_overlap=cfg.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    async def run(self, state: AgentState) -> dict[str, Any]:
        search_results = state.get("search_results", [])
        if not search_results:
            return {
                "reasoning_steps": self._append_reasoning(
                    state, "No search results to embed."
                )
            }

        total_upserted = 0

        for result in search_results:
            content = result.get("full_content") or result.get("snippet", "")
            url = result.get("url", "")
            if not content.strip():
                continue

            # Chunk
            chunks = self._splitter.split_text(content)
            if not chunks:
                continue

            # Embed (batch)
            try:
                vectors = await self._llm.aembed(chunks)
            except Exception as exc:
                self.logger.warning("embed_failed", url=url, error=str(exc))
                continue

            # Build metadata
            metadatas = [
                {
                    "source_url": url,
                    "title": result.get("title", ""),
                    "chunk_index": i,
                    "query_type": state.get("query_type", "general"),
                }
                for i in range(len(chunks))
            ]

            # Namespace: per-URL for web content
            namespace = web_namespace(url) if url else state.get("pinecone_namespace", "general")

            # Upsert
            try:
                n = await self._pinecone.aupsert(
                    vectors=vectors,
                    texts=chunks,
                    metadatas=metadatas,
                    namespace=namespace,
                )
                total_upserted += n
            except Exception as exc:
                self.logger.warning("upsert_failed", url=url, error=str(exc))

        self.logger.info("embedding_done", total_upserted=total_upserted)
        return {
            "reasoning_steps": self._append_reasoning(
                state, f"Embedded and upserted {total_upserted} chunks into Pinecone."
            )
        }