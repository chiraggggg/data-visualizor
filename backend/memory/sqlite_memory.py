"""
Local SQLite memory layer using aiosqlite (async).
Stores: conversation history, user preferences, query cache, agent traces.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import aiosqlite
import structlog

from backend.config import Settings, get_settings

logger = structlog.get_logger(__name__)

_CREATE_TABLES = """
CREATE TABLE IF NOT EXISTS conversations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT    NOT NULL,
    role        TEXT    NOT NULL,          -- 'user' | 'assistant' | 'system'
    content     TEXT    NOT NULL,
    metadata    TEXT    DEFAULT '{}',
    created_at  REAL    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_conv_session ON conversations(session_id);

CREATE TABLE IF NOT EXISTS preferences (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL,
    updated_at  REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS query_cache (
    query_hash  TEXT PRIMARY KEY,
    query_text  TEXT NOT NULL,
    result      TEXT NOT NULL,
    namespace   TEXT NOT NULL,
    created_at  REAL NOT NULL,
    ttl_seconds INTEGER DEFAULT 3600
);

CREATE TABLE IF NOT EXISTS agent_traces (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT    NOT NULL,
    agent_name  TEXT    NOT NULL,
    input       TEXT    NOT NULL,
    output      TEXT    NOT NULL,
    duration_ms INTEGER,
    created_at  REAL    NOT NULL
);
"""


class SQLiteMemory:
    """Async SQLite memory store. Call `await memory.init()` before use."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._cfg = settings or get_settings()
        self._db_path = str(self._cfg.sqlite_db_path)
        self._conn: aiosqlite.Connection | None = None

    async def init(self) -> None:
        """Open connection and create tables."""
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self._db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.executescript(_CREATE_TABLES)
        await self._conn.commit()
        logger.info("sqlite_memory_initialized", path=self._db_path)

    async def close(self) -> None:
        if self._conn:
            await self._conn.close()

    # ── Conversations ─────────────────────────────────────────────────────────

    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        assert self._conn, "Call init() first"
        await self._conn.execute(
            """
            INSERT INTO conversations (session_id, role, content, metadata, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (session_id, role, content, json.dumps(metadata or {}), time.time()),
        )
        await self._conn.commit()

    async def get_history(
        self,
        session_id: str,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        assert self._conn, "Call init() first"
        async with self._conn.execute(
            """
            SELECT role, content, metadata, created_at
            FROM conversations
            WHERE session_id = ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (session_id, limit),
        ) as cursor:
            rows = await cursor.fetchall()
        return [
            {
                "role": r["role"],
                "content": r["content"],
                "metadata": json.loads(r["metadata"]),
                "created_at": r["created_at"],
            }
            for r in reversed(rows)
        ]

    async def clear_session(self, session_id: str) -> None:
        assert self._conn, "Call init() first"
        await self._conn.execute(
            "DELETE FROM conversations WHERE session_id = ?", (session_id,)
        )
        await self._conn.commit()

    # ── Preferences ───────────────────────────────────────────────────────────

    async def set_preference(self, key: str, value: Any) -> None:
        assert self._conn, "Call init() first"
        await self._conn.execute(
            """
            INSERT INTO preferences (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
            """,
            (key, json.dumps(value), time.time()),
        )
        await self._conn.commit()

    async def get_preference(self, key: str, default: Any = None) -> Any:
        assert self._conn, "Call init() first"
        async with self._conn.execute(
            "SELECT value FROM preferences WHERE key = ?", (key,)
        ) as cursor:
            row = await cursor.fetchone()
        return json.loads(row["value"]) if row else default

    # ── Query Cache ───────────────────────────────────────────────────────────

    async def cache_result(
        self,
        query_hash: str,
        query_text: str,
        result: Any,
        namespace: str,
        ttl_seconds: int = 3600,
    ) -> None:
        assert self._conn, "Call init() first"
        await self._conn.execute(
            """
            INSERT INTO query_cache (query_hash, query_text, result, namespace, created_at, ttl_seconds)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(query_hash) DO UPDATE SET
                result=excluded.result,
                created_at=excluded.created_at
            """,
            (query_hash, query_text, json.dumps(result), namespace, time.time(), ttl_seconds),
        )
        await self._conn.commit()

    async def get_cached(self, query_hash: str) -> Any | None:
        assert self._conn, "Call init() first"
        async with self._conn.execute(
            "SELECT result, created_at, ttl_seconds FROM query_cache WHERE query_hash = ?",
            (query_hash,),
        ) as cursor:
            row = await cursor.fetchone()
        if not row:
            return None
        if time.time() - row["created_at"] > row["ttl_seconds"]:
            await self._conn.execute(
                "DELETE FROM query_cache WHERE query_hash = ?", (query_hash,)
            )
            await self._conn.commit()
            return None
        return json.loads(row["result"])

    # ── Agent Traces ──────────────────────────────────────────────────────────

    async def log_trace(
        self,
        session_id: str,
        agent_name: str,
        input_data: Any,
        output_data: Any,
        duration_ms: int | None = None,
    ) -> None:
        assert self._conn, "Call init() first"
        await self._conn.execute(
            """
            INSERT INTO agent_traces (session_id, agent_name, input, output, duration_ms, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                agent_name,
                json.dumps(input_data),
                json.dumps(output_data),
                duration_ms,
                time.time(),
            ),
        )
        await self._conn.commit()