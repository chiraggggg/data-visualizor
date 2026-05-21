"""
FastAPI entrypoint.
Production-ready async application.
"""

from __future__ import annotations

import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path

import structlog
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure backend can be imported when running main.py from the backend/ directory.
if __package__ is None:
    project_root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(project_root))

from backend.api.routes import router as api_router
from backend.api.websocket import router as ws_router
from backend.config import get_settings
from backend.memory.sqlite_memory import SQLiteMemory

cfg = get_settings()

# ── Logging ───────────────────────────────────────────────────────────────────

structlog.configure(
    wrapper_class=structlog.make_filtering_bound_logger(cfg.log_level),
)

logger = structlog.get_logger(__name__)


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("app_starting")

    # Initialize memory
    memory = SQLiteMemory()
    await memory.init()

    app.state.memory = memory

    logger.info("startup_complete")

    yield

    logger.info("app_shutting_down")

    await memory.close()


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Visual Intelligence API",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Middleware ────────────────────────────────────────────────────────────────

@app.middleware("http")
async def request_timing(request, call_next):
    start = time.perf_counter()

    response = await call_next(request)

    duration = time.perf_counter() - start

    response.headers["X-Process-Time"] = f"{duration:.4f}"

    return response


# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(api_router, prefix="/api")

app.include_router(ws_router)


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host=cfg.app_host,
        port=cfg.app_port,
        reload=cfg.app_env == "development",
    )