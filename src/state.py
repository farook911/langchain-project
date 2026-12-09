from __future__ import annotations

from typing import Annotated, Any
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    # --- Ticket ---
    ticket: dict[str, Any]
    ticket_id: str
    customer_id: str
    thread_id: str

    # --- Memory ---
    short_term_history: list[dict]
    long_term_memory: dict[str, Any]

    # --- Investigation ---
    retrieved_cases: list[dict]
    classification: dict[str, Any] | None
    hypothesis: str | None
    active_skill: str | None
    tool_calls_made: list[str]

    # --- Clarification (interrupt/resume) ---
    needs_clarification: bool
    clarification_question: str | None
    clarification_answer: str | None

    # --- Resolution ---
    resolution: str | None
    escalation_required: bool
    escalation_reason: str | None
    confidence: float
    evidence: list[str]
    analysis: str | None

    # --- Control flow ---
    retry_count: int
    max_retries: int
    evaluation_passed: bool
    evaluation_scores: dict[str, float]

    # --- LLM messages (append-only) ---
    messages: Annotated[list, add_messages]
