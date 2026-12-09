from langchain_core.tools import tool
from src.memory.long_term import get_queue_stats
from src.rag.vectorstore import search_tickets
from src.config import HISTORICAL_COLLECTION


@tool
def compute_queue_stats(queue: str = "", tag: str = "") -> dict:
    """Compute statistics for a support queue or tag from historical data.

    Args:
        queue: The queue name to filter by (e.g., 'billing', 'technical'). Empty for all queues.
        tag: Optional tag to analyze frequency across historical tickets.

    Returns:
        Statistics including total cases, resolved rate, avg confidence, and tag frequency.
    """
    db_stats = get_queue_stats(queue if queue else None)

    tag_count = 0
    if tag:
        results = search_tickets(tag, HISTORICAL_COLLECTION, k=50)
        tag_count = sum(1 for r in results if tag.lower() in str(r.get("tags", "")).lower())

    return {
        "queue": queue or "all",
        "total_cases_in_db": db_stats.get("total", 0),
        "resolved_cases": db_stats.get("resolved", 0),
        "avg_confidence": round(db_stats.get("avg_confidence") or 0.0, 3),
        "tag_frequency": tag_count if tag else "N/A (no tag provided)",
    }
