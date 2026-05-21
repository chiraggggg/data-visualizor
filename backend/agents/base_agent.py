"""
Base agent class and shared AgentState TypedDict for LangGraph.
All agents inherit from BaseAgent and operate on AgentState.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any, Literal

import structlog
from langgraph.graph import MessagesState
from typing_extensions import TypedDict

logger = structlog.get_logger(__name__)


# ── Shared Graph State ────────────────────────────────────────────────────────

class AgentState(MessagesState):
    """
    Shared state flowing through the entire LangGraph pipeline.
    All agents read from and write to this state.
    """

    # ── Input ─────────────────────────────────────────────────────────────────
    session_id: str
    user_query: str
    query_type: Literal[
        "math", "process", "data", "general", "visualization", "unknown"
    ]

    # ── Research / RAG ────────────────────────────────────────────────────────
    search_results: list[dict[str, Any]]
    retrieved_context: list[dict[str, Any]]
    pinecone_namespace: str

    # ── Reasoning ─────────────────────────────────────────────────────────────
    reasoning_steps: list[str]
    intermediate_data: dict[str, Any]

    # ── Code / Visualization ──────────────────────────────────────────────────
    generated_code: str
    code_language: Literal["python", "javascript", "mermaid", "graphviz", "latex"]
    visualization_type: str
    visualization_config: dict[str, Any]
    chart_data: dict[str, Any]

    # ── Output ────────────────────────────────────────────────────────────────
    final_answer: str
    visualization_json: dict[str, Any]   # Plotly JSON spec
    narration: str                        # NL explanation of the chart
    error: str | None

    # ── Control ───────────────────────────────────────────────────────────────
    next_agent: str
    iteration: int
    max_iterations: int


# ── Base Agent ────────────────────────────────────────────────────────────────

class BaseAgent(ABC):
    """
    Abstract base for all agents in the pipeline.
    Each agent implements `run(state)` and returns a partial state update.
    """

    name: str = "base_agent"

    def __init__(self) -> None:
        self.logger = structlog.get_logger(self.__class__.__name__)

    @abstractmethod
    async def run(self, state: AgentState) -> dict[str, Any]:
        """
        Execute agent logic.
        Returns a dict of state keys to update (partial state).
        """
        ...

    async def __call__(self, state: AgentState) -> dict[str, Any]:
        """LangGraph node entry point — wraps run() with timing + error handling."""
        start = time.monotonic()
        self.logger.info("agent_start", agent=self.name, session=state.get("session_id"))
        try:
            result = await self.run(state)
            duration_ms = int((time.monotonic() - start) * 1000)
            self.logger.info(
                "agent_done",
                agent=self.name,
                duration_ms=duration_ms,
            )
            return result
        except Exception as exc:
            self.logger.exception("agent_error", agent=self.name, error=str(exc))
            return {"error": str(exc), "next_agent": "error_handler"}

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _append_reasoning(
        self, state: AgentState, step: str
    ) -> list[str]:
        steps = list(state.get("reasoning_steps", []))
        steps.append(f"[{self.name}] {step}")
        return steps