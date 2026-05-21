"""
Builds and executes the LangGraph visualization pipeline.
"""

from __future__ import annotations

from typing import Any

import structlog

from backend.agents.base_agent import AgentState
from backend.agents.chart_selector_agent import ChartSelectorAgent
from backend.agents.coder_agent import CoderAgent
from backend.agents.debugger_agent import DebuggerAgent
from backend.agents.embedding_agent import EmbeddingAgent
from backend.agents.explainability_agent import ExplainabilityAgent
from backend.agents.math_agent import MathAgent
from backend.agents.process_agent import ProcessAgent
from backend.agents.retrieval_agent import RetrievalAgent
from backend.agents.supervisor import build_graph
from backend.agents.web_research_agent import WebResearchAgent
from backend.memory.sqlite_memory import SQLiteMemory

logger = structlog.get_logger(__name__)


class VisualizationPipeline:
    """
    High-level orchestration wrapper around LangGraph.
    """

    def __init__(
        self,
        memory: SQLiteMemory,
    ) -> None:
        self._memory = memory

        # ── Instantiate agents ────────────────────────────────────────────────

        self.web_research_agent = WebResearchAgent()

        self.embedding_agent = EmbeddingAgent()

        self.retrieval_agent = RetrievalAgent(memory=memory)

        self.math_agent = MathAgent()

        self.process_agent = ProcessAgent()

        self.chart_selector_agent = ChartSelectorAgent()

        self.coder_agent = CoderAgent()

        self.debugger_agent = DebuggerAgent()

        self.explainability_agent = ExplainabilityAgent()

        # ── Build LangGraph ───────────────────────────────────────────────────

        self.graph = build_graph(
            web_research_agent=self.web_research_agent,
            embedding_agent=self.embedding_agent,
            retrieval_agent=self.retrieval_agent,
            math_agent=self.math_agent,
            process_agent=self.process_agent,
            chart_selector_agent=self.chart_selector_agent,
            coder_agent=self.coder_agent,
            debugger_agent=self.debugger_agent,
            explainability_agent=self.explainability_agent,
        )

    async def run(
        self,
        session_id: str,
        query: str,
    ) -> dict[str, Any]:
        """
        Execute the full graph.
        """

        initial_state: AgentState = {
            "messages": [],
            "session_id": session_id,
            "user_query": query,
            "query_type": "unknown",
            "search_results": [],
            "retrieved_context": [],
            "pinecone_namespace": "general",
            "reasoning_steps": [],
            "intermediate_data": {},
            "generated_code": "",
            "code_language": "python",
            "visualization_type": "",
            "visualization_config": {},
            "chart_data": {},
            "final_answer": "",
            "visualization_json": {},
            "narration": "",
            "error": None,
            "next_agent": "",
            "iteration": 0,
            "max_iterations": 10,
        }

        result = await self.graph.ainvoke(initial_state)

        return dict(result)