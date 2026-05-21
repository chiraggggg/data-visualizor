"""
Pydantic v2 request/response schemas.
"""

from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class VisualizationRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    session_id: str = Field(default_factory=lambda: str(uuid4()))
    stream: bool = True


class VisualizationResponse(BaseModel):
    session_id: str

    query_type: str

    final_answer: str

    narration: str

    visualization_type: str

    visualization_json: dict[str, Any]

    reasoning_steps: list[str]

    error: str | None = None


class HealthResponse(BaseModel):
    status: Literal["ok"]

    app_env: str

    version: str


class WebSocketEvent(BaseModel):
    event: str

    agent: str | None = None

    data: dict[str, Any] = Field(default_factory=dict)