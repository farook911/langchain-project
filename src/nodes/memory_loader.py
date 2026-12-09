"""
Node: memory_loader
Loads short-term thread state and customer long-term memory.
"""
from __future__ import annotations

from src.state import AgentState
from src.memory.long_term import load_customer, get_customer_cases


def memory_loader_node(state: AgentState) -> dict:
    customer_id = state["customer_id"]

    customer = load_customer(customer_id)
    past_cases = get_customer_cases(customer_id, limit=5)

    long_term_memory = {
        "profile": customer.get("profile", {}),
        "name": customer.get("name", ""),
        "email": customer.get("email", ""),
        "past_cases_summary": [
            {
                "ticket_id": c["ticket_id"],
                "subject": c["subject"],
                "status": c["status"],
            }
            for c in past_cases
        ],
        "repeat_issue": _detect_repeat_issue(state["ticket"], past_cases),
    }

    return {"long_term_memory": long_term_memory}


def _detect_repeat_issue(ticket: dict, past_cases: list[dict]) -> bool:
    subject_words = set(ticket.get("subject", "").lower().split())
    for case in past_cases:
        case_words = set(case.get("subject", "").lower().split())
        if len(subject_words & case_words) >= 2:
            return True
    return False
