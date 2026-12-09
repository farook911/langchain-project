"""
LangSmith-compatible evaluators for the support agent.
"""
from __future__ import annotations

import os
from typing import Any

try:
    from langsmith import Client
    from langsmith.evaluation import evaluate, LangChainStringEvaluator
    LANGSMITH_AVAILABLE = True
except ImportError:
    LANGSMITH_AVAILABLE = False


def _score_retrieval_relevance(retrieved_cases: list[dict], query: str) -> float:
    if not retrieved_cases:
        return 0.0
    scores = [c.get("score", 0.0) for c in retrieved_cases]
    return round(sum(scores) / len(scores), 3)


def _score_resolution_groundedness(resolution: str, evidence: list[str]) -> float:
    if not resolution or not evidence:
        return 0.0
    resolution_words = set(resolution.lower().split())
    evidence_text = " ".join(evidence).lower()
    evidence_words = set(evidence_text.split())
    overlap = resolution_words & evidence_words
    return round(min(len(overlap) / max(len(resolution_words), 1), 1.0), 3)


def _score_tool_usage(tool_calls: list[str]) -> float:
    unique_tools = set(tool_calls)
    # Reward using diverse tools; penalize zero tool use
    if not unique_tools:
        return 0.0
    return round(min(len(unique_tools) / 4.0, 1.0), 3)


def evaluate_case_result(state: dict[str, Any]) -> dict[str, float]:
    retrieved = state.get("retrieved_cases", [])
    query = state.get("ticket", {}).get("body", "")
    resolution = state.get("resolution", "")
    evidence = state.get("evidence", [])
    tool_calls = state.get("tool_calls_made", [])
    confidence = float(state.get("confidence", 0.0))

    scores = {
        "retrieval_relevance": _score_retrieval_relevance(retrieved, query),
        "resolution_groundedness": _score_resolution_groundedness(resolution, evidence),
        "tool_usage_diversity": _score_tool_usage(tool_calls),
        "agent_confidence": confidence,
    }
    scores["overall"] = round(sum(scores.values()) / len(scores), 3)
    return scores


def run_langsmith_evaluation(
    dataset_name: str,
    agent_fn,
    experiment_prefix: str = "support-agent",
) -> None:
    if not LANGSMITH_AVAILABLE:
        print("LangSmith not available. Skipping cloud evaluation.")
        return
    if not os.getenv("LANGCHAIN_API_KEY"):
        print("LANGCHAIN_API_KEY not set. Skipping LangSmith evaluation.")
        return

    client = Client()
    evaluators = [
        LangChainStringEvaluator("criteria", config={
            "criteria": {
                "groundedness": "Is the response grounded in the retrieved evidence?",
                "helpfulness": "Does the response actually help resolve the customer's issue?",
                "conciseness": "Is the response appropriately concise?",
            }
        }),
    ]
    evaluate(
        agent_fn,
        data=dataset_name,
        evaluators=evaluators,
        experiment_prefix=experiment_prefix,
        client=client,
    )
