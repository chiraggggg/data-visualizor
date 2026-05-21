"""
Explainability Agent
- Generates a natural language narration of the visualization
- Highlights key insights, trends, anomalies
- Produces a final_answer combining narration + visualization metadata
"""

from __future__ import annotations

import json
from typing import Any

import structlog

from backend.agents.base_agent import AgentState, BaseAgent
from backend.llm.chatllm_client import ChatLLMClient

logger = structlog.get_logger(__name__)

_EXPLAIN_SYSTEM = """You are a data storytelling expert.
Given a visualization and its underlying data/analysis, write a clear, insightful narration.

Your narration should:
1. Describe what the visualization shows in plain language.
2. Highlight the 2-3 most important insights or patterns.
3. Mention any anomalies, outliers, or surprising findings.
4. Provide actionable takeaways if applicable.
5. Be concise: 3-5 sentences max.

Respond in this JSON format:
{
  "narration": "<​3-5 sentence explanation>",
  "key_insights": ["insight 1", "insight 2", "insight 3"],
  "summary": "<​1 sentence TL;DR>"
}"""


class ExplainabilityAgent(BaseAgent):
    name = "explainability_agent"

    def __init__(self) -> None:
        super().__init__()
        self._llm = ChatLLMClient()

    async def run(self, state: AgentState) -> dict[str, Any]:
        query = state["user_query"]
        chart_type = state.get("visualization_type", "chart")
        chart_data = state.get("chart_data", {})
        intermediate = state.get("intermediate_data", {})
        reasoning_steps = state.get("reasoning_steps", [])
        viz_json = state.get("visualization_json", {})

        # Build context for LLM
        context_parts = [f"User query: {query}", f"Chart type: {chart_type}"]

        if chart_data.get("concept"):
            context_parts.append(f"Mathematical concept: {chart_data['concept']}")

        if chart_data.get("title"):
            context_parts.append(f"Chart title: {chart_data['title']}")

        # Include math steps if available
        math_analysis = intermediate.get("math_analysis", {})
        if math_analysis.get("steps"):
            steps_str = "\n".join(f"  - {s}" for s in math_analysis["steps"][:5])
            context_parts.append(f"Analysis steps:\n{steps_str}")

        # Include process description if available
        process_analysis = intermediate.get("process_analysis", {})
        if process_analysis.get("description"):
            context_parts.append(f"Process description: {process_analysis['description']}")

        # Include data summary
        if chart_data.get("x") and chart_data.get("y"):
            x_vals = chart_data["x"]
            y_vals = chart_data["y"]
            if isinstance(y_vals, list) and y_vals:
                import numpy as np
                y_arr = [v for v in y_vals if v is not None]
                if y_arr:
                    context_parts.append(
                        f"Data range: x=[{min(x_vals):.2f}, {max(x_vals):.2f}], "
                        f"y=[{min(y_arr):.2f}, {max(y_arr):.2f}], "
                        f"y_mean={sum(y_arr)/len(y_arr):.2f}"
                    )

        user_msg = "\n".join(context_parts)

        raw = await self._llm.achat(
            messages=[
                {"role": "system", "content": _EXPLAIN_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.3,
            max_tokens=512,
        )

        try:
            start = raw.index("{")
            end = raw.rindex("}") + 1
            result = json.loads(raw[start:end])
        except (ValueError, json.JSONDecodeError):
            result = {
                "narration": raw,
                "key_insights": [],
                "summary": raw[:100],
            }

        narration = result.get("narration", "")
        key_insights = result.get("key_insights", [])
        summary = result.get("summary", "")

        # Build final answer
        final_answer = f"{summary}\n\n{narration}"
        if key_insights:
            insights_str = "\n".join(f"• {i}" for i in key_insights)
            final_answer += f"\n\nKey Insights:\n{insights_str}"

        self.logger.info("explainability_done", insights=len(key_insights))

        return {
            "narration": narration,
            "final_answer": final_answer,
            "reasoning_steps": self._append_reasoning(
                state,
                f"Generated narration with {len(key_insights)} key insights.",
            ),
        }