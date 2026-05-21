"""
Chart Selector Agent
- Intelligently selects the best chart type based on data characteristics
- Considers: data shape, query intent, cardinality, time-series, distributions
- Outputs visualization_type + visualization_config for the Coder Agent
"""

from __future__ import annotations

import json
from typing import Any

import structlog

from backend.agents.base_agent import AgentState, BaseAgent
from backend.llm.chatllm_client import ChatLLMClient

logger = structlog.get_logger(__name__)

_SELECTOR_SYSTEM = """You are a data visualization expert.
Given a user query, query type, and available data, select the BEST chart type.

Available chart types:
- line          : trends over time, continuous functions
- bar           : comparisons, categorical data
- scatter       : correlations, distributions, clusters
- pie / donut   : proportions (use sparingly, max 7 slices)
- histogram     : frequency distributions
- heatmap       : matrix data, correlations
- box           : statistical distributions, outliers
- area          : cumulative trends
- treemap       : hierarchical proportions
- sankey        : flows, transitions
- radar         : multivariate comparisons
- 3d_surface    : 3D mathematical functions
- network       : graph/network data
- mermaid       : process flows, diagrams (already set by process agent)
- table         : structured tabular data

Respond ONLY in this JSON format:
{
  "chart_type": "<​type>",
  "rationale": "<​1-2 sentence explanation>",
  "config": {
    "color_scheme": "<​plotly color scale name>",
    "show_legend": true,
    "interactive": true,
    "animation": false,
    "additional_traces": []
  }
}"""


class ChartSelectorAgent(BaseAgent):
    name = "chart_selector_agent"

    def __init__(self) -> None:
        super().__init__()
        self._llm = ChatLLMClient()

    async def run(self, state: AgentState) -> dict[str, Any]:
        # If process agent already set mermaid, skip selection
        if state.get("visualization_type") == "mermaid":
            return {
                "reasoning_steps": self._append_reasoning(
                    state, "Mermaid diagram already selected by process agent."
                )
            }

        query = state["user_query"]
        query_type = state.get("query_type", "general")
        chart_data = state.get("chart_data", {})
        intermediate = state.get("intermediate_data", {})

        user_msg = (
            f"Query: {query}\n"
            f"Query type: {query_type}\n"
            f"Available data keys: {list(chart_data.keys())}\n"
            f"Data type hint: {chart_data.get('data_type', 'unknown')}\n"
            f"Concept: {chart_data.get('concept', '')}"
        )

        raw = await self._llm.achat(
            messages=[
                {"role": "system", "content": _SELECTOR_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.1,
            max_tokens=512,
        )

        try:
            start = raw.index("{")
            end = raw.rindex("}") + 1
            result = json.loads(raw[start:end])
        except (ValueError, json.JSONDecodeError):
            result = {
                "chart_type": "line",
                "rationale": "Default fallback.",
                "config": {"color_scheme": "plotly", "show_legend": True, "interactive": True},
            }

        chart_type = result.get("chart_type", "line")
        config = result.get("config", {})

        self.logger.info(
            "chart_selected",
            chart_type=chart_type,
            rationale=result.get("rationale", ""),
        )

        return {
            "visualization_type": chart_type,
            "visualization_config": config,
            "reasoning_steps": self._append_reasoning(
                state,
                f"Selected '{chart_type}': {result.get('rationale', '')}",
            ),
        }