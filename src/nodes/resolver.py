"""
Node: resolver
Generates the final grounded resolution or confirms escalation.
"""
from __future__ import annotations

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
from src.state import AgentState
from src.config import LLM_MODEL, ANTHROPIC_API_KEY
from src.skills import load_skill


def resolver_node(state: AgentState) -> dict:
    if state.get("escalation_required"):
        return _build_escalation_output(state)

    llm = ChatAnthropic(model=LLM_MODEL, api_key=ANTHROPIC_API_KEY, temperature=0)
    skill_text = load_skill("customer_response")

    evidence_text = "\n".join(
        f"- Ticket {c.get('ticket_id', 'N/A')}: {c.get('resolution', c.get('answer', ''))[:300]}"
        for c in state.get("retrieved_cases", [])[:4]
        if c.get("resolution") or c.get("answer")
    )

    system = SystemMessage(content=skill_text)
    human = HumanMessage(content=(
        f"## Ticket\n"
        f"Subject: {state['ticket'].get('subject', '')}\n"
        f"Body: {state['ticket'].get('body', '')}\n\n"
        f"## Analysis\n{state.get('analysis', '')}\n\n"
        f"## Evidence from Historical Cases\n{evidence_text or 'No direct resolution found in history.'}\n\n"
        f"## Preliminary Resolution\n{state.get('resolution', 'Not yet determined.')}\n\n"
        f"Draft the final customer-facing resolution response."
    ))

    response = llm.invoke([system, human])
    resolution_text = response.content.strip()

    return {
        "resolution": resolution_text,
        "messages": [response],
    }


def _build_escalation_output(state: AgentState) -> dict:
    reason = state.get("escalation_reason", "Issue requires senior review.")
    resolution = (
        f"Your case has been escalated to our specialist team.\n"
        f"Reason: {reason}\n"
        f"You will be contacted within the next business hour."
    )
    return {"resolution": resolution}
