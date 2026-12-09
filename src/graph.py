"""
Main LangGraph graph definition.

Topology:
  intake → load_memory → retrieve → triage → retrieve → investigate
  investigate → (needs_clarification) → clarify → retrieve → investigate
  investigate → (escalate) → resolve → evaluate → persist → END
  investigate → (resolved) → resolve → evaluate
  evaluate → (passed) → persist → END
  evaluate → (retry) → retrieve → investigate  [max MAX_RETRIES]
  evaluate → (max retries hit) → persist → END
"""
from __future__ import annotations

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from src.state import AgentState
from src.nodes.intake import intake_node
from src.nodes.memory_loader import memory_loader_node
from src.nodes.triage import triage_node
from src.nodes.retriever import retriever_node
from src.nodes.investigator import investigator_node
from src.nodes.clarifier import clarifier_node
from src.nodes.resolver import resolver_node
from src.nodes.evaluator import evaluator_node
from src.nodes.persister import persister_node
from src.config import MAX_RETRIES


# ── Routing functions ──────────────────────────────────────────────────────────

def route_after_investigate(state: AgentState) -> str:
    if state.get("needs_clarification"):
        return "clarify"
    if state.get("escalation_required"):
        return "resolve"
    if state.get("resolution") and state.get("confidence", 0) >= 0.5:
        return "resolve"
    return "resolve"  # Always proceed; evaluator handles quality gate


def route_after_evaluate(state: AgentState) -> str:
    if state.get("evaluation_passed"):
        return "persist"
    retry = state.get("retry_count", 0)
    max_r = state.get("max_retries", MAX_RETRIES)
    if retry >= max_r:
        return "persist"  # Give up retrying; persist best effort
    return "retrieve"  # Loop back for more evidence


def route_after_clarify(state: AgentState) -> str:
    return "retrieve"  # Always re-retrieve after clarification


# ── Build the graph ────────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    builder = StateGraph(AgentState)

    builder.add_node("intake", intake_node)
    builder.add_node("load_memory", memory_loader_node)
    builder.add_node("retrieve", retriever_node)
    builder.add_node("triage", triage_node)
    builder.add_node("investigate", investigator_node)
    builder.add_node("clarify", clarifier_node)
    builder.add_node("resolve", resolver_node)
    builder.add_node("evaluate", evaluator_node)
    builder.add_node("persist", persister_node)

    # Fixed edges
    builder.set_entry_point("intake")
    builder.add_edge("intake", "load_memory")
    builder.add_edge("load_memory", "retrieve")
    builder.add_edge("retrieve", "triage")
    builder.add_edge("triage", "investigate")
    builder.add_edge("resolve", "evaluate")
    builder.add_edge("persist", END)

    # Conditional edges
    builder.add_conditional_edges(
        "investigate",
        route_after_investigate,
        {"clarify": "clarify", "resolve": "resolve"},
    )
    builder.add_conditional_edges(
        "clarify",
        route_after_clarify,
        {"retrieve": "retrieve"},
    )
    builder.add_conditional_edges(
        "evaluate",
        route_after_evaluate,
        {"persist": "persist", "retrieve": "retrieve"},
    )

    # After retry retrieve, go back to investigate (not triage)
    # We need a flag to route retrieve → triage (first time) vs retrieve → investigate (retry)
    # Solution: use a second retrieve path post-triage
    # Actually above: retrieve → triage is the first path.
    # The retry path: evaluate → retrieve → triage → investigate (re-triage with new evidence is fine)

    return builder


def compile_graph(checkpointer=None):
    builder = build_graph()
    saver = checkpointer or MemorySaver()
    return builder.compile(
        checkpointer=saver,
        interrupt_before=["clarify"],  # Pause before clarify node for human input
    )


def build_output(state: AgentState) -> dict:
    classification = state.get("classification") or {}
    return {
        "ticket_id": state.get("ticket_id"),
        "classification": {
            "queue": classification.get("queue", ""),
            "type": classification.get("type", ""),
            "priority": classification.get("priority", ""),
            "tags": classification.get("tags", []),
        },
        "evidence": state.get("evidence", []),
        "analysis": state.get("analysis", ""),
        "resolution": state.get("resolution", ""),
        "escalation": {
            "required": state.get("escalation_required", False),
            "reason": state.get("escalation_reason", ""),
        },
        "confidence": round(state.get("confidence", 0.0), 3),
        "evaluation_scores": state.get("evaluation_scores", {}),
    }
