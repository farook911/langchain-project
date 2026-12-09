"""
Node: triage
Classifies the ticket using the triage skill and historical evidence.
"""
from __future__ import annotations

import json
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
from src.state import AgentState
from src.config import LLM_MODEL, ANTHROPIC_API_KEY
from src.skills import load_skill


def triage_node(state: AgentState) -> dict:
    llm = ChatAnthropic(model=LLM_MODEL, api_key=ANTHROPIC_API_KEY, temperature=0)
    skill_text = load_skill("triage")

    ticket = state["ticket"]
    retrieved = state.get("retrieved_cases", [])

    evidence_text = ""
    if retrieved:
        evidence_text = "\n\nRelevant historical cases:\n" + "\n".join(
            f"- [{c.get('ticket_id', 'N/A')}] {c.get('text', '')[:200]} "
            f"(queue={c.get('queue', '')}, type={c.get('type', '')}, priority={c.get('priority', '')})"
            for c in retrieved[:3]
        )

    system = SystemMessage(content=skill_text)
    human = HumanMessage(content=(
        f"Ticket Subject: {ticket.get('subject', '')}\n"
        f"Ticket Body: {ticket.get('body', '')}"
        f"{evidence_text}\n\n"
        "Classify this ticket. Return ONLY valid JSON with keys: queue, type, priority, tags."
    ))

    response = llm.invoke([system, human])
    text = response.content.strip()

    # Extract JSON from response
    classification = _parse_json(text)

    return {
        "classification": classification,
        "active_skill": "triage",
        "messages": [response],
    }


def _parse_json(text: str) -> dict:
    try:
        start = text.find("{")
        end = text.rfind("}") + 1
        return json.loads(text[start:end])
    except Exception:
        return {"queue": "general", "type": "question", "priority": "medium", "tags": []}
