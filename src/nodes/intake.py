"""
Node: intake
Receives a new ticket, assigns IDs, and persists it as an open case.
"""
from __future__ import annotations

import uuid
from src.state import AgentState
from src.memory.long_term import init_db, save_case
from langchain_core.messages import HumanMessage


def intake_node(state: AgentState) -> dict:
    init_db()

    ticket = state["ticket"]
    ticket_id = ticket.get("ticket_id") or str(uuid.uuid4())[:8]
    customer_id = ticket.get("customer_id") or ticket.get("email", "unknown")

    # Persist as open case immediately
    save_case({
        "ticket_id": ticket_id,
        "customer_id": customer_id,
        "subject": ticket.get("subject", ""),
        "body": ticket.get("body", ""),
        "status": "open",
    })

    user_msg = HumanMessage(
        content=f"[Ticket {ticket_id}]\nSubject: {ticket.get('subject', '')}\n\n{ticket.get('body', '')}"
    )

    return {
        "ticket_id": ticket_id,
        "customer_id": customer_id,
        "ticket": {**ticket, "ticket_id": ticket_id, "customer_id": customer_id},
        "short_term_history": [],
        "retrieved_cases": [],
        "tool_calls_made": [],
        "needs_clarification": False,
        "clarification_question": None,
        "clarification_answer": None,
        "classification": None,
        "hypothesis": None,
        "resolution": None,
        "escalation_required": False,
        "escalation_reason": None,
        "confidence": 0.0,
        "evidence": [],
        "analysis": None,
        "retry_count": 0,
        "max_retries": state.get("max_retries", 3),
        "evaluation_passed": False,
        "evaluation_scores": {},
        "messages": [user_msg],
    }
