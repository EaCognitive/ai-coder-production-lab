# Agent Design

This repository models an agentic workflow without requiring live LLM calls.

- Workflow Orchestrator: owns state, routing, confidence thresholds, and final validation.
- Intake and Safety Agent: screens untrusted ticket text for policy and prompt-injection signals.
- Retrieval Service: loads, chunks, and retrieves local KB evidence.
- Classification Agent: assigns controlled category and priority with missing metadata.
- Diagnostic Reasoner: decides whether the ticket is resolved, refused, or needs clarification.
- Quality Gate: validates schema, confidence, grounding, and safety flags.

Handoffs are explicit in `WorkflowState`. Agents do not share hidden memory. Each step receives typed inputs and writes typed outputs.
