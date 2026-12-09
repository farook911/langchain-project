"""
Node: retriever
Performs RAG retrieval of historical cases. Can be called multiple times.
"""
from __future__ import annotations

from src.state import AgentState
from src.rag.vectorstore import search_tickets
from src.config import MAX_RETRIEVED_CASES, HISTORICAL_COLLECTION, RESOLVED_COLLECTION


def retriever_node(state: AgentState) -> dict:
    ticket = state["ticket"]
    classification = state.get("classification") or {}

    query = _build_query(ticket, classification, state.get("hypothesis"))

    # Parallel retrieval from both collections
    historical = search_tickets(
        query,
        collection=HISTORICAL_COLLECTION,
        k=MAX_RETRIEVED_CASES,
    )
    resolved = search_tickets(
        query,
        collection=RESOLVED_COLLECTION,
        k=MAX_RETRIEVED_CASES,
    )

    # Merge and deduplicate by ticket_id
    all_cases = {c.get("ticket_id", i): c for i, c in enumerate(historical + resolved)}
    merged = sorted(all_cases.values(), key=lambda x: x.get("score", 0), reverse=True)

    return {"retrieved_cases": merged[:MAX_RETRIEVED_CASES * 2]}


def _build_query(ticket: dict, classification: dict, hypothesis: str | None) -> str:
    parts = [ticket.get("subject", ""), ticket.get("body", "")[:300]]
    if classification.get("queue"):
        parts.append(f"queue:{classification['queue']}")
    if classification.get("type"):
        parts.append(f"type:{classification['type']}")
    if hypothesis:
        parts.append(hypothesis)
    return " ".join(filter(None, parts))
