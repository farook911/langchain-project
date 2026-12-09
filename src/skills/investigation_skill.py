INVESTIGATION_SKILL = """
## Skill: Incident Investigation

You are investigating a support ticket. Use the available tools and retrieved cases to build a grounded resolution.

### Investigation Process
1. **Form a hypothesis** from the ticket content and triage classification.
2. **Retrieve evidence**: Use `search_similar_tickets` to find the most relevant historical cases.
3. **Inspect resolutions**: Read multiple case resolutions — look for consensus and conflicts.
4. **Use targeted retrieval**: After an initial hypothesis, search again with more specific terms.
5. **Use `get_customer_history`**: Check if this customer has had similar issues before.
6. **Check queue stats**: Use `compute_queue_stats` to understand if this is a widespread issue.
7. **Synthesize**: Compare all evidence. Note where cases agree and where they conflict.

### Evidence Quality Rules
- Prefer cases with high relevance scores (> 0.7).
- If top cases have conflicting resolutions, explicitly note the conflict.
- Minimum 2 supporting cases before concluding — otherwise ask for clarification.
- Never fabricate information not present in the retrieved cases.

### When to Ask for Clarification
Ask if:
- The ticket lacks critical details (error message, account ID, steps to reproduce).
- Retrieved cases split evenly between two different resolutions.
- The issue matches a pattern that requires confirmation of a specific condition.

Ask ONE focused question per turn.

### Investigation Output
Produce a concise analysis:
- Hypothesis tested
- Evidence supporting and contradicting
- Recommended resolution or next step
"""
