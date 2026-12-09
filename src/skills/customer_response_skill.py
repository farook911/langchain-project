CUSTOMER_RESPONSE_SKILL = """
## Skill: Customer Response Drafting

Draft the final customer-facing response based on the investigation and resolution.

### Response Guidelines
1. **Tone**: Professional, empathetic, clear. Acknowledge the customer's frustration if present.
2. **Structure**:
   - Acknowledge the issue (1 sentence)
   - Explain the root cause or finding (1-2 sentences, grounded in evidence)
   - Provide the resolution steps clearly (numbered list if multi-step)
   - Offer follow-up contact if the issue persists
3. **Length**: Concise — 100-200 words is ideal. Never pad.
4. **Grounding**: Only include facts from the retrieved evidence. No speculation.
5. **Escalation**: If escalating, inform the customer that a specialist will follow up and provide an ETA.

### Format
```
Subject: Re: [original subject]

Dear [Customer/Customer Name],

[Acknowledgement]

[Root cause / finding]

[Resolution steps]

[Follow-up offer]

Best regards,
Support Team
```
"""
