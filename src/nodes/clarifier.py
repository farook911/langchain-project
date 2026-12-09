"""
Node: clarifier
Interrupts the graph and waits for user input, then resumes.
Uses LangGraph's interrupt mechanism.
"""
from __future__ import annotations

from langgraph.types import interrupt
from src.state import AgentState
from src.memory.short_term import append_turn


def clarifier_node(state: AgentState) -> dict:
    question = state.get("clarification_question") or "Could you provide more details about your issue?"

    # This call interrupts the graph and surfaces the question to the user.
    # Execution resumes when the graph is re-invoked with the user's answer
    # via Command(resume=answer) or by updating the state.
    answer = interrupt({"clarification_question": question})

    history = append_turn(
        state.get("short_term_history", []),
        "agent",
        f"[Clarification] {question}",
    )
    history = append_turn(history, "user", str(answer))

    return {
        "clarification_answer": str(answer),
        "needs_clarification": False,
        "clarification_question": None,
        "short_term_history": history,
    }
