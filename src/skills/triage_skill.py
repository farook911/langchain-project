TRIAGE_SKILL = """
## Skill: Ticket Triage

Your task is to classify this support ticket accurately before investigation begins.

### Classification Fields
- **queue**: The support queue this ticket belongs to (e.g., billing, technical, account, shipping, returns, general).
- **type**: Issue type (e.g., bug, question, feature_request, complaint, refund, account_issue).
- **priority**: Urgency level — critical, high, medium, or low.
  - critical: service outage, data loss, security issue, revenue impact
  - high: blocked user, repeated failures, VIP customer
  - medium: degraded experience, workaround available
  - low: cosmetic, informational, improvement request
- **tags**: 1-5 keywords describing the issue (e.g., ["login", "password_reset", "2fa"]).

### Triage Rules
1. Read both subject and body carefully.
2. Look for signals: urgency words, error codes, repeated issues, customer frustration.
3. Cross-reference with retrieved historical cases to validate your classification.
4. If the queue or type is unclear, prefer broader categories and note the ambiguity.
5. Output classification as structured JSON.

### Output Format
```json
{
  "queue": "...",
  "type": "...",
  "priority": "...",
  "tags": ["...", "..."]
}
```
"""
