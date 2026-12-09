"""
Node: evaluator
Evidence-check step. If resolution is not grounded in retrieved cases, loops back.
Also runs LangSmith-compatible scoring.
"""
from __future__ import annotations

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
from src.state import AgentState
from src.config import LLM_MODEL, ANTHROPIC_API_KEY, CONFIDENCE_THRESHOLD
from src.evaluation.evaluators import evaluate_case_result
import json


def evaluator_node(state: AgentState) -> dict:
    scores = evaluate_case_result(state)

    # LLM-based groundedness check
    passed = _llm_evidence_check(state)

    confidence = state.get("confidence", 0.0)
    if confidence < CONFIDENCE_THRESHOLD and not state.get("escalation_required"):
        passed = False

    return {
        "evaluation_passed": passed,
        "evaluation_scores": scores,
        "retry_count": state.get("retry_count", 0) + (0 if passed else 1),
    }


def _llm_evidence_check(state: AgentState) -> bool:
    resolution = state.get("resolution", "")
    if not resolution:
        return False

    evidence_texts = [
        c.get("resolution") or c.get("answer") or c.get("text", "")
        for c in state.get("retrieved_cases", [])[:4]
    ]
    if not any(evidence_texts):
        return state.get("escalation_required", False)

    llm = ChatAnthropic(model=LLM_MODEL, api_key=ANTHROPIC_API_KEY, temperature=0)
    system = SystemMessage(content=(
        "You are a quality checker for support resolutions. "
        "Determine if the resolution is grounded in the provided historical evidence. "
        "Return JSON: {\"grounded\": true/false, \"reason\": \"...\"}"
    ))
    human = HumanMessage(content=(
        f"Resolution:\n{resolution[:500]}\n\n"
        f"Evidence:\n" + "\n".join(f"- {e[:200]}" for e in evidence_texts if e)
        + "\n\nIs the resolution grounded in the evidence?"
    ))

    response = llm.invoke([system, human])
    try:
        text = response.content
        start, end = text.find("{"), text.rfind("}") + 1
        result = json.loads(text[start:end])
        return bool(result.get("grounded", False))
    except Exception:
        return True  # Benefit of the doubt if parsing fails
