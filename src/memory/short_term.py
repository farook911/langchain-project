"""
Short-term memory: conversation context within a single thread.
Stored in LangGraph state; this module provides helpers.
"""
from __future__ import annotations
from typing import Any


def build_context_summary(state: dict[str, Any]) -> str:
    ticket = state.get("ticket", {})
    history = state.get("short_term_history", [])
    parts = [
        f"Ticket Subject: {ticket.get('subject', 'N/A')}",
        f"Customer: {state.get('customer_id', 'unknown')}",
        f"Turn count: {len(history)}",
    ]
    if state.get("classification"):
        c = state["classification"]
        parts.append(
            f"Triage: queue={c.get('queue')}, type={c.get('type')}, priority={c.get('priority')}"
        )
    if state.get("clarification_answer"):
        parts.append(f"User clarified: {state['clarification_answer']}")
    return "\n".join(parts)


def append_turn(history: list[dict], role: str, content: str) -> list[dict]:
    return history + [{"role": role, "content": content}]


def get_last_n_turns(history: list[dict], n: int = 6) -> list[dict]:
    return history[-n:] if len(history) > n else history
