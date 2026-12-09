from src.skills.triage_skill import TRIAGE_SKILL
from src.skills.investigation_skill import INVESTIGATION_SKILL
from src.skills.escalation_skill import ESCALATION_SKILL
from src.skills.customer_response_skill import CUSTOMER_RESPONSE_SKILL

SKILL_REGISTRY = {
    "triage": TRIAGE_SKILL,
    "investigation": INVESTIGATION_SKILL,
    "escalation": ESCALATION_SKILL,
    "customer_response": CUSTOMER_RESPONSE_SKILL,
}


def load_skill(name: str) -> str:
    if name not in SKILL_REGISTRY:
        raise ValueError(f"Unknown skill: {name}. Available: {list(SKILL_REGISTRY)}")
    return SKILL_REGISTRY[name]


def select_skill(classification: dict | None, needs_escalation: bool = False) -> str:
    if needs_escalation:
        return "escalation"
    if not classification:
        return "triage"
    priority = (classification.get("priority") or "").lower()
    if priority in ("critical", "high"):
        return "escalation"
    return "investigation"
