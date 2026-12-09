from src.tools.search_similar import search_similar_tickets
from src.tools.get_ticket import get_ticket_by_id
from src.tools.customer_history import get_customer_history
from src.tools.queue_stats import compute_queue_stats
from src.tools.escalate import escalate_ticket

ALL_TOOLS = [
    search_similar_tickets,
    get_ticket_by_id,
    get_customer_history,
    compute_queue_stats,
    escalate_ticket,
]
