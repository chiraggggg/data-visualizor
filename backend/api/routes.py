"""
Main API routes.
"""

from __future__ import annotations

import traceback

import structlog
from fastapi import APIRouter, Depends, HTTPException

from backend.api.dependencies import get_memory
from backend.api.pipeline import VisualizationPipeline
from backend.api.schemas import (
    HealthResponse,
    VisualizationRequest,
    VisualizationResponse,
)
from backend.config import get_settings
from backend.memory.sqlite_memory import SQLiteMemory

logger = structlog.get_logger(__name__)

router = APIRouter()

cfg = get_settings()


@router.get(
    "/health",
    response_model=HealthResponse,
)
async def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_env=cfg.app_env,
        version="1.0.0",
    )


@router.post(
    "/visualize",
    response_model=VisualizationResponse,
)
async def visualize(
    request: VisualizationRequest,
    memory: SQLiteMemory = Depends(get_memory),
) -> VisualizationResponse:
    """
    Main visualization endpoint.
    """

    try:
        # ── Save user message ────────────────────────────────────────────────

        await memory.add_message(
            session_id=request.session_id,
            role="user",
            content=request.query,
        )

        # ── Execute pipeline ─────────────────────────────────────────────────

        pipeline = VisualizationPipeline(memory=memory)

        result = await pipeline.run(
            session_id=request.session_id,
            query=request.query,
        )

        # ── Save assistant response ──────────────────────────────────────────

        await memory.add_message(
            session_id=request.session_id,
            role="assistant",
            content=result.get("final_answer", ""),
            metadata={
                "visualization_type": result.get("visualization_type"),
            },
        )

        return VisualizationResponse(
            session_id=request.session_id,
            query_type=result.get("query_type", "general"),
            final_answer=result.get("final_answer", ""),
            narration=result.get("narration", ""),
            visualization_type=result.get("visualization_type", ""),
            visualization_json=result.get("visualization_json", {}),
            reasoning_steps=result.get("reasoning_steps", []),
            error=result.get("error"),
        )

    except Exception as exc:
        logger.exception("visualization_failed")

        raise HTTPException(
            status_code=500,
            detail={
                "error": str(exc),
                "traceback": traceback.format_exc(),
            },
        )