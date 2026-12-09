from langchain_core.tools import tool
from src.memory.long_term import load_customer, get_customer_cases


@tool
def get_customer_history(customer_id: str, limit: int = 5) -> dict:
    """Retrieve a customer's profile and their recent support case history.

    Args:
        customer_id: The customer identifier.
        limit: Maximum number of past cases to return (default 5).

    Returns:
        Customer profile and list of recent cases with statuses and resolutions.
    """
    profile = load_customer(customer_id)
    cases = get_customer_cases(customer_id, limit=limit)
    return {
        "customer_id": customer_id,
        "profile": profile.get("profile", {}),
        "name": profile.get("name", ""),
        "email": profile.get("email", ""),
        "past_cases": cases,
        "total_past_cases": len(cases),
    }
