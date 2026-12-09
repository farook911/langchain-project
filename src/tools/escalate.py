from langchain_core.tools import tool
from src.memory.long_term import update_case_status


@tool
def escalate_ticket(ticket_id: str, reason: str, priority: str = "high") -> dict:
    """Escalate a support ticket to a human agent or senior tier.

    Use this when: evidence is insufficient, the issue is novel/complex,
    the customer is experiencing a critical failure, or confidence is too low.

    Args:
        ticket_id: The ticket to escalate.
        reason: Clear explanation of why escalation is needed.
        priority: Escalation priority - 'high', 'critical', or 'normal' (default 'high').

    Returns:
        Escalation confirmation with routing recommendation.
    """
    update_case_status(ticket_id, "escalated")
    routing = {
        "critical": "Immediate senior engineer + account manager",
        "high": "Senior support engineer within 1 hour",
        "normal": "Next available senior agent",
    }.get(priority, "Senior support engineer")

    return {
        "ticket_id": ticket_id,
        "escalated": True,
        "reason": reason,
        "priority": priority,
        "routing": routing,
        "status": "escalated",
    }
