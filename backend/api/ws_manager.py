"""
WebSocket connection manager for real-time streaming.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class WSConnectionManager:
    """
    Tracks websocket connections per session.
    Allows broadcasting agent events to all listeners.
    """

    def __init__(self) -> None:
        self._connections: dict[str, list[WebSocket]] = defaultdict(list)

    async def connect(self, session_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[session_id].append(websocket)

    def disconnect(self, session_id: str, websocket: WebSocket) -> None:
        if session_id not in self._connections:
            return

        if websocket in self._connections[session_id]:
            self._connections[session_id].remove(websocket)

        if not self._connections[session_id]:
            del self._connections[session_id]

    async def send(
        self,
        session_id: str,
        event: str,
        data: dict[str, Any],
        agent: str | None = None,
    ) -> None:
        payload = {
            "event": event,
            "agent": agent,
            "data": data,
        }

        dead_connections = []

        for ws in self._connections.get(session_id, []):
            try:
                await ws.send_json(payload)
            except Exception:
                dead_connections.append(ws)

        for ws in dead_connections:
            self.disconnect(session_id, ws)

    async def broadcast_agent_start(
        self,
        session_id: str,
        agent_name: str,
    ) -> None:
        await self.send(
            session_id=session_id,
            event="agent_started",
            agent=agent_name,
            data={},
        )

    async def broadcast_agent_done(
        self,
        session_id: str,
        agent_name: str,
        result: dict[str, Any],
    ) -> None:
        await self.send(
            session_id=session_id,
            event="agent_completed",
            agent=agent_name,
            data=result,
        )

    async def broadcast_error(
        self,
        session_id: str,
        error: str,
    ) -> None:
        await self.send(
            session_id=session_id,
            event="error",
            data={"error": error},
        )


ws_manager = WSConnectionManager()