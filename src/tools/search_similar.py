from langchain_core.tools import tool
from src.rag.vectorstore import search_tickets
from src.config import MAX_RETRIEVED_CASES, HISTORICAL_COLLECTION, RESOLVED_COLLECTION


@tool
def search_similar_tickets(
    query: str,
    k: int = 5,
    collection: str = "both",
    queue_filter: str = "",
) -> list[dict]:
    """Search for similar historical support tickets using semantic similarity.

    Args:
        query: The search query describing the issue.
        k: Number of results to return (default 5).
        collection: 'historical', 'resolved', or 'both' (default 'both').
        queue_filter: Optional queue name to filter results (e.g. 'billing', 'technical').

    Returns:
        List of similar tickets with metadata and relevance scores.
    """
    k = min(k, MAX_RETRIEVED_CASES)
    filter_meta = {"queue": queue_filter} if queue_filter else None

    results = []
    if collection in ("historical", "both"):
        results += search_tickets(query, HISTORICAL_COLLECTION, k=k, filter_meta=filter_meta)
    if collection in ("resolved", "both"):
        results += search_tickets(query, RESOLVED_COLLECTION, k=k, filter_meta=filter_meta)

    results.sort(key=lambda x: x.get("score", 0), reverse=True)
    return results[:k]
