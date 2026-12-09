from langchain_core.tools import tool
from src.memory.long_term import get_case


@tool
def get_ticket_by_id(ticket_id: str) -> dict:
    """Retrieve a specific support ticket by its ID from the case database.

    Args:
        ticket_id: The unique identifier of the ticket.

    Returns:
        Ticket details including subject, body, classification, resolution and status.
    """
    case = get_case(ticket_id)
    if not case:
        return {"error": f"Ticket {ticket_id} not found in local database."}
    return case
