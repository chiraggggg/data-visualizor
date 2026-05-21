"""
Realtime websocket endpoints.
"""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.api.ws_manager import ws_manager

router = APIRouter()


@router.websocket("/ws/{session_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    session_id: str,
) -> None:
    """
    Client websocket for:
    - realtime agent updates
    - streaming reasoning
    - visualization progress
    """

    await ws_manager.connect(session_id, websocket)

    try:
        while True:
            # Keep alive
            await websocket.receive_text()

    except WebSocketDisconnect:
        ws_manager.disconnect(session_id, websocket)