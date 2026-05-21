"""
FastAPI dependency providers.
Singleton-style resource management.
"""

from __future__ import annotations

from functools import lru_cache

from backend.config import Settings, get_settings
from backend.llm.chatllm_client import ChatLLMClient
from backend.memory.sqlite_memory import SQLiteMemory
from backend.retrieval.pinecone_client import PineconeClient


@lru_cache(maxsize=1)
def get_llm_client() -> ChatLLMClient:
    return ChatLLMClient()


@lru_cache(maxsize=1)
def get_pinecone_client() -> PineconeClient:
    return PineconeClient()


_memory_instance: SQLiteMemory | None = None


async def get_memory() -> SQLiteMemory:
    global _memory_instance

    if _memory_instance is None:
        _memory_instance = SQLiteMemory()
        await _memory_instance.init()

    return _memory_instance


def get_config() -> Settings:
    return get_settings()