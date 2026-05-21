"""
Process Agent
- Handles workflow, pipeline, BPMN, and flowchart queries
- Generates Mermaid.js diagrams and Graphviz DOT notation
- Also produces structured node/edge data for interactive D3 graphs
"""

from __future__ import annotations

import json
import re
from typing import Any

import structlog

from backend.agents.base_agent import AgentState, BaseAgent
from backend.llm.chatllm_client import ChatLLMClient

logger = structlog.get_logger(__name__)

_PROCESS_SYSTEM = """You are an expert in process modeling, workflow design, and system architecture.
Given a process/workflow query, produce a structured JSON response.

Respond ONLY in this exact JSON format:
{
  "title": "<​diagram title>",
  "description": "<​brief description>",
  "diagram_type": "<​flowchart|sequence|stateDiagram|gantt|mindmap>",
  "mermaid_code": "<​valid mermaid diagram code>",
  "nodes": [
    {"id": "n1", "label": "<​label>", "type": "<​start|end|process|decision|data>"}
  ],
  "edges": [
    {"from": "n1", "to": "n2", "label": "<​optional label>"}
  ],
  "steps": ["step 1", "step 2", ...]
}"""


class ProcessAgent(BaseAgent):
    name = "process_agent"

    def __init__(self) -> None:
        super().__init__()
        self._llm = ChatLLMClient()

    def _build_context(self, state: AgentState) -> str:
        chunks = state.get("retrieved_context", [])
        return "\n\n".join(c["text"] for c in chunks[:3] if c.get("text"))

    def _validate_mermaid(self, code: str) -> str:
        """Basic cleanup of mermaid code."""
        code = code.strip()
        # Remove markdown fences if present
        code = re.sub(r"^```(?:mermaid)?\n?", "", code)
        code = re.sub(r"\n?```$", "", code)
        return code.strip()

    async def run(self, state: AgentState) -> dict[str, Any]:
        query = state["user_query"]
        context = self._build_context(state)

        user_msg = f"Query: {query}"
        if context:
            user_msg += f"\n\nContext:\n{context[:2000]}"

        raw = await self._llm.achat(
            messages=[
                {"role": "system", "content": _PROCESS_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.2,
            max_tokens=2048,
        )

        # Parse JSON
        try:
            start = raw.index("{")
            end = raw.rindex("}") + 1
            result = json.loads(raw[start:end])
        except (ValueError, json.JSONDecodeError):
            result = {
                "title": query,
                "description": raw,
                "diagram_type": "flowchart",
                "mermaid_code": f"flowchart TD\n    A[{query}]",
                "nodes": [],
                "edges": [],
                "steps": [],
            }

        # Clean mermaid code
        if result.get("mermaid_code"):
            result["mermaid_code"] = self._validate_mermaid(result["mermaid_code"])

        intermediate_data = {"process_analysis": result}
        chart_data = {
            "title": result.get("title", query),
            "diagram_type": result.get("diagram_type", "flowchart"),
            "mermaid_code": result.get("mermaid_code", ""),
            "nodes": result.get("nodes", []),
            "edges": result.get("edges", []),
        }

        return {
            "intermediate_data": intermediate_data,
            "chart_data": chart_data,
            "visualization_type": "mermaid",
            "code_language": "mermaid",
            "reasoning_steps": self._append_reasoning(
                state,
                f"Generated {result.get('diagram_type')} diagram with "
                f"{len(result.get('nodes', []))} nodes.",
            ),
        }