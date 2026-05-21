"""
Math Agent
- Handles mathematical queries: equations, calculus, algebra, statistics
- Uses SymPy for symbolic math, NumPy/SciPy for numerical computation
- Prepares structured data for the visualization pipeline
"""

from __future__ import annotations

import json
import textwrap
from typing import Any

import numpy as np
import structlog
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr

from backend.agents.base_agent import AgentState, BaseAgent
from backend.llm.chatllm_client import ChatLLMClient

logger = structlog.get_logger(__name__)

_MATH_SYSTEM = """You are an expert mathematician and data scientist.
Given a math query and optional context, you must:
1. Identify the mathematical concept(s) involved.
2. Solve or analyze the problem step by step.
3. Produce structured JSON output for visualization.

Always respond in this exact JSON format:
{
  "concept": "<​e.g. quadratic function, normal distribution, matrix>",
  "steps": ["step 1", "step 2", ...],
  "expression": "<​sympy-parseable expression if applicable, else null>",
  "x_range": [<min>, <max>],
  "x_label": "<​label>",
  "y_label": "<​label>",
  "title": "<​chart title>",
  "data_type": "<​function|distribution|matrix|sequence|other>",
  "extra_params": {}
}"""


class MathAgent(BaseAgent):
    name = "math_agent"

    def __init__(self) -> None:
        super().__init__()
        self._llm = ChatLLMClient()

    def _build_context(self, state: AgentState) -> str:
        chunks = state.get("retrieved_context", [])
        if not chunks:
            return ""
        return "\n\n".join(c["text"] for c in chunks[:3] if c.get("text"))

    async def _analyze_with_llm(
        self, query: str, context: str
    ) -> dict[str, Any]:
        """Ask LLM to analyze the math query and return structured JSON."""
        user_msg = f"Query: {query}"
        if context:
            user_msg += f"\n\nContext:\n{context[:2000]}"

        raw = await self._llm.achat(
            messages=[
                {"role": "system", "content": _MATH_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.1,
            max_tokens=1024,
        )

        # Extract JSON from response
        try:
            start = raw.index("{")
            end = raw.rindex("}") + 1
            return json.loads(raw[start:end])
        except (ValueError, json.JSONDecodeError):
            return {"concept": "unknown", "steps": [raw], "expression": None}

    def _evaluate_expression(
        self,
        expr_str: str,
        x_range: list[float],
    ) -> dict[str, Any]:
        """Evaluate a SymPy expression over x_range and return plot data."""
        try:
            x = sp.Symbol("x")
            expr = parse_expr(expr_str)
            f = sp.lambdify(x, expr, modules=["numpy"])
            xs = np.linspace(x_range[0], x_range[1], 300)
            ys = f(xs)

            ys = np.asarray(ys)
            if ys.shape == ():
                ys = np.full(xs.shape, float(ys), dtype=float)
            if ys.dtype == object:
                try:
                    ys = ys.astype(float)
                except Exception:
                    ys = np.full(xs.shape, np.nan, dtype=float)

            if np.iscomplexobj(ys):
                ys = np.real_if_close(ys, tol=1e-8)
                if np.iscomplexobj(ys):
                    ys = np.full(xs.shape, np.nan, dtype=float)

            try:
                finite = np.isfinite(ys)
                ys = np.where(finite, ys, np.nan)
            except Exception:
                ys = np.full(xs.shape, np.nan, dtype=float)

            return {
                "x": xs.tolist(),
                "y": ys.tolist(),
                "latex": sp.latex(expr),
            }
        except Exception as exc:
            logger.warning("sympy_eval_failed", error=str(exc))
            return {}

    async def run(self, state: AgentState) -> dict[str, Any]:
        query = state["user_query"]
        context = self._build_context(state)

        # 1. LLM analysis
        analysis = await self._analyze_with_llm(query, context)

        steps = analysis.get("steps", [])
        expr_str = analysis.get("expression")
        x_range = analysis.get("x_range", [-10, 10])
        data_type = analysis.get("data_type", "function")

        # 2. Numerical evaluation (if expression provided)
        chart_data: dict[str, Any] = {
            "concept": analysis.get("concept", ""),
            "title": analysis.get("title", query),
            "x_label": analysis.get("x_label", "x"),
            "y_label": analysis.get("y_label", "y"),
            "data_type": data_type,
        }

        if expr_str:
            evaluated = self._evaluate_expression(expr_str, x_range)
            chart_data.update(evaluated)

        # 3. Build intermediate_data for downstream agents
        intermediate_data = {
            "math_analysis": analysis,
            "chart_data": chart_data,
        }

        reasoning = self._append_reasoning(
            state,
            f"Analyzed '{analysis.get('concept')}' with {len(steps)} steps.",
        )

        return {
            "intermediate_data": intermediate_data,
            "chart_data": chart_data,
            "reasoning_steps": reasoning,
            "visualization_type": "line" if data_type == "function" else "auto",
        }