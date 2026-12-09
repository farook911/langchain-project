"""
Node: persister
Saves the final case result to SQLite and re-indexes in ChromaDB for future retrieval.
"""
from __future__ import annotations

from src.state import AgentState
from src.memory.long_term import save_case, update_case_status, save_customer
from src.rag.vectorstore import add_resolved_case


def persister_node(state: AgentState) -> dict:
    ticket = state["ticket"]
    ticket_id = state["ticket_id"]
    customer_id = state["customer_id"]
    classification = state.get("classification") or {}

    final_case = {
        "ticket_id": ticket_id,
        "customer_id": customer_id,
        "subject": ticket.get("subject", ""),
        "body": ticket.get("body", ""),
        "classification": classification,
        "resolution": state.get("resolution", ""),
        "escalation_required": state.get("escalation_required", False),
        "escalation_reason": state.get("escalation_reason", ""),
        "confidence": state.get("confidence", 0.0),
        "evidence": state.get("evidence", []),
        "analysis": state.get("analysis", ""),
        "status": "escalated" if state.get("escalation_required") else "resolved",
    }

    save_case(final_case)
    update_case_status(ticket_id, final_case["status"])

    # Update long-term customer memory with notable patterns
    _update_customer_memory(state)

    # Index resolved case in vector store for future retrieval
    if not state.get("escalation_required") and state.get("confidence", 0) >= 0.5:
        add_resolved_case({
            **final_case,
            "queue": classification.get("queue", ""),
            "type": classification.get("type", ""),
            "priority": classification.get("priority", ""),
            "tags": classification.get("tags", []),
        })

    return {}


def _update_customer_memory(state: AgentState) -> None:
    customer_id = state["customer_id"]
    classification = state.get("classification") or {}
    long_term = state.get("long_term_memory") or {}
    profile = long_term.get("profile", {})

    # Store only meaningful patterns, not raw ticket data
    past_queues = profile.get("queues_seen", [])
    queue = classification.get("queue", "")
    if queue and queue not in past_queues:
        past_queues = (past_queues + [queue])[-5:]  # Keep last 5

    is_repeat = long_term.get("repeat_issue", False)
    repeat_count = profile.get("repeat_issue_count", 0)
    if is_repeat:
        repeat_count += 1

    save_customer(customer_id, {
        "profile": {
            "queues_seen": past_queues,
            "repeat_issue_count": repeat_count,
            "last_priority": classification.get("priority", ""),
        }
    })
