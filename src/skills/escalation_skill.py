ESCALATION_SKILL = """
## Skill: Escalation Assessment

Determine whether this ticket must be escalated to a human agent or senior tier.

### Escalation Criteria (escalate if ANY apply)
1. **Critical priority**: Service outage, data loss, security breach, payment failure.
2. **Novel issue**: No historical cases match well (top score < 0.5).
3. **Conflicting evidence**: Historical cases give contradictory resolutions with no clear winner.
4. **Repeated failure**: Customer has 3+ unresolved cases on the same issue.
5. **Low confidence**: After full investigation, resolution confidence < 0.5.
6. **Explicit request**: Customer explicitly asked for a human agent.
7. **Legal/compliance**: Issue involves legal threats, regulatory data, or PII exposure.

### Escalation Output
If escalating, use the `escalate_ticket` tool and produce:
```json
{
  "escalation_required": true,
  "escalation_reason": "...",
  "priority": "critical|high|normal",
  "routing": "..."
}
```

### Non-Escalation
If the ticket does NOT meet escalation criteria, proceed to resolution.
Explain briefly why escalation is not needed.
"""
