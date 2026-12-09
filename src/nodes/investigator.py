"""
Node: investigator
Tool-calling ReAct agent that investigates the ticket using skills and tools.
The LLM decides which tools to call; this is NOT a fixed sequence.
"""
from __future__ import annotations

import json
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from src.state import AgentState
from src.config import LLM_MODEL, ANTHROPIC_API_KEY
from src.skills import load_skill, select_skill
from src.tools import ALL_TOOLS
from src.memory.short_term import build_context_summary, get_last_n_turns


def investigator_node(state: AgentState) -> dict:
    llm = ChatAnthropic(model=LLM_MODEL, api_key=ANTHROPIC_API_KEY, temperature=0)
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    skill_name = select_skill(state.get("classification"), state.get("escalation_required", False))
    skill_text = load_skill(skill_name)

    context = build_context_summary(state)
    retrieved_summary = _format_retrieved(state.get("retrieved_cases", []))
    history = get_last_n_turns(state.get("short_term_history", []))

    system_prompt = f"{skill_text}\n\n## Current Context\n{context}"

    human_content = (
        f"## Ticket\nSubject: {state['ticket'].get('subject', '')}\n"
        f"Body: {state['ticket'].get('body', '')}\n\n"
        f"## Retrieved Historical Cases\n{retrieved_summary}\n\n"
        f"## Customer Long-term Memory\n{json.dumps(state.get('long_term_memory', {}), indent=2)}\n\n"
    )
    if state.get("clarification_answer"):
        human_content += f"## Customer Clarification\n{state['clarification_answer']}\n\n"
    if state.get("hypothesis"):
        human_content += f"## Current Hypothesis\n{state['hypothesis']}\n\n"

    human_content += (
        "Investigate this ticket. Use tools as needed. "
        "If you need clarification, set needs_clarification=true in your analysis JSON. "
        "Return your investigation result as JSON with keys: "
        "hypothesis, analysis, needs_clarification, clarification_question, "
        "confidence (0-1), evidence (list of ticket IDs), resolution (if confident), "
        "escalation_required, escalation_reason."
    )

    messages = [SystemMessage(content=system_prompt), HumanMessage(content=human_content)]

    # Agentic tool-use loop (up to 5 iterations)
    tool_calls_made = list(state.get("tool_calls_made", []))
    for _ in range(5):
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            break

        for tc in response.tool_calls:
            tool_calls_made.append(tc["name"])
            tool_result = _run_tool(tc)
            from langchain_core.messages import ToolMessage
            messages.append(ToolMessage(content=str(tool_result), tool_call_id=tc["id"]))

    # Parse final response
    result = _parse_investigation(response.content)

    return {
        "hypothesis": result.get("hypothesis", state.get("hypothesis")),
        "analysis": result.get("analysis", ""),
        "needs_clarification": result.get("needs_clarification", False),
        "clarification_question": result.get("clarification_question"),
        "confidence": float(result.get("confidence", 0.0)),
        "evidence": result.get("evidence", []),
        "resolution": result.get("resolution"),
        "escalation_required": result.get("escalation_required", False),
        "escalation_reason": result.get("escalation_reason"),
        "active_skill": skill_name,
        "tool_calls_made": tool_calls_made,
        "messages": [response],
    }


def _format_retrieved(cases: list[dict]) -> str:
    if not cases:
        return "No historical cases retrieved yet."
    lines = []
    for c in cases[:6]:
        lines.append(
            f"[{c.get('ticket_id', 'N/A')}] score={c.get('score', 0):.2f} | "
            f"queue={c.get('queue', '')} type={c.get('type', '')} priority={c.get('priority', '')}\n"
            f"  Text: {c.get('text', '')[:200]}\n"
            f"  Resolution: {c.get('resolution', c.get('answer', 'N/A'))[:200]}"
        )
    return "\n".join(lines)


def _run_tool(tool_call: dict):
    tool_map = {t.name: t for t in ALL_TOOLS}
    tool = tool_map.get(tool_call["name"])
    if not tool:
        return f"Tool {tool_call['name']} not found."
    try:
        return tool.invoke(tool_call["args"])
    except Exception as e:
        return f"Tool error: {e}"


def _parse_investigation(text: str) -> dict:
    try:
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(text[start:end])
    except Exception:
        pass
    return {
        "analysis": text,
        "confidence": 0.3,
        "needs_clarification": False,
        "evidence": [],
    }
