"""
Master Supervisor — LangGraph StateGraph orchestrator.
Routes queries to the correct specialist agents and manages the full pipeline.
"""

from __future__ import annotations

from typing import Any, Literal

import structlog
from langchain_core.messages import HumanMessage
from langgraph.graph import END, START, StateGraph

from backend.agents.base_agent import AgentState, BaseAgent
from backend.config import get_settings
from backend.llm.chatllm_client import ChatLLMClient

logger = structlog.get_logger(__name__)

cfg = get_settings()
llm = ChatLLMClient()

# ── Intent Classification ─────────────────────────────────────────────────────

_CLASSIFY_PROMPT = """You are an intent classifier for a visualization AI system.
Classify the user query into exactly ONE of these categories:
- math       : equations, calculus, algebra, geometry, statistics, proofs
- process    : workflows, pipelines, BPMN, flowcharts, step-by-step processes
- data       : datasets, CSV analysis, trends, comparisons, distributions
- visualization : explicit chart/graph/plot requests
- general    : everything else

Respond with ONLY the category word, nothing else.

Query: {query}"""


async def classify_intent(state: AgentState) -> dict[str, Any]:
    """Classify the user query and set query_type + next_agent."""
    query = state["user_query"]
    category = await llm.achat(
        messages=[
            {"role": "user", "content": _CLASSIFY_PROMPT.format(query=query)}
        ],
        temperature=0.0,
        max_tokens=10,
    )
    category = category.strip().lower()
    if category not in {"math", "process", "data", "visualization", "general"}:
        category = "general"

    # Map category → namespace
    ns_map = {
        "math": "math",
        "process": "process",
        "data": "general",
        "visualization": "general",
        "general": "general",
    }

    logger.info("intent_classified", query=query[:60], category=category)
    return {
        "query_type": category,
        "pinecone_namespace": ns_map[category],
        "iteration": 0,
        "max_iterations": cfg.max_agent_iterations,
        "reasoning_steps": [f"[supervisor] Intent classified as: {category}"],
        "error": None,
    }


# ── Routing Logic ─────────────────────────────────────────────────────────────

def route_after_classify(
    state: AgentState,
) -> Literal["web_research", "retrieval", "math", "process", "visualization"]:
    """Decide which agent runs first based on query type."""
    qt = state.get("query_type", "general")
    routing = {
        "math": "math",
        "process": "process",
        "data": "web_research",
        "visualization": "retrieval",
        "general": "web_research",
    }
    return routing.get(qt, "web_research")  # type: ignore[return-value]


def route_after_research(
    state: AgentState,
) -> Literal["embedding", "retrieval"]:
    """After web research, embed new content then retrieve."""
    results = state.get("search_results", [])
    return "embedding" if results else "retrieval"


def route_to_visualization(
    state: AgentState,
) -> Literal["chart_selector", "end"]:
    """After domain processing, go to chart selection or end."""
    if state.get("error"):
        return "end"
    return "chart_selector"


def route_after_coder(
    state: AgentState,
) -> Literal["debugger", "explainability"]:
    """If code has errors, debug; otherwise explain."""
    code = state.get("generated_code", "")
    error = state.get("error")
    return "debugger" if error else "explainability"


# ── Graph Builder ─────────────────────────────────────────────────────────────

def build_graph(
    web_research_agent: BaseAgent,
    embedding_agent: BaseAgent,
    retrieval_agent: BaseAgent,
    math_agent: BaseAgent,
    process_agent: BaseAgent,
    chart_selector_agent: BaseAgent,
    coder_agent: BaseAgent,
    debugger_agent: BaseAgent,
    explainability_agent: BaseAgent,
) -> StateGraph:
    """
    Assemble the full LangGraph StateGraph.
    Returns a compiled graph ready for invocation.
    """
    graph = StateGraph(AgentState)

    # ── Nodes ─────────────────────────────────────────────────────────────────
    graph.add_node("supervisor", classify_intent)
    graph.add_node("web_research", web_research_agent)
    graph.add_node("embedding", embedding_agent)
    graph.add_node("retrieval", retrieval_agent)
    graph.add_node("math", math_agent)
    graph.add_node("process", process_agent)
    graph.add_node("chart_selector", chart_selector_agent)
    graph.add_node("coder", coder_agent)
    graph.add_node("debugger", debugger_agent)
    graph.add_node("explainability", explainability_agent)

    # ── Edges ─────────────────────────────────────────────────────────────────
    graph.add_edge(START, "supervisor")

    graph.add_conditional_edges(
        "supervisor",
        route_after_classify,
        {
            "web_research": "web_research",
            "retrieval": "retrieval",
            "math": "math",
            "process": "process",
            "visualization": "retrieval",
        },
    )

    graph.add_conditional_edges(
        "web_research",
        route_after_research,
        {"embedding": "embedding", "retrieval": "retrieval"},
    )

    graph.add_edge("embedding", "retrieval")

    # After retrieval → domain agents
    graph.add_conditional_edges(
        "retrieval",
        lambda s: s.get("query_type", "general"),
        {
            "math": "math",
            "process": "process",
            "data": "chart_selector",
            "visualization": "chart_selector",
            "general": "chart_selector",
        },
    )

    graph.add_conditional_edges(
        "math",
        route_to_visualization,
        {"chart_selector": "chart_selector", "end": END},
    )

    graph.add_conditional_edges(
        "process",
        route_to_visualization,
        {"chart_selector": "chart_selector", "end": END},
    )

    graph.add_edge("chart_selector", "coder")

    graph.add_conditional_edges(
        "coder",
        route_after_coder,
        {"debugger": "debugger", "explainability": "explainability"},
    )

    graph.add_edge("debugger", "explainability")
    graph.add_edge("explainability", END)

    return graph.compile()