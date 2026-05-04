# Prompt Lifecycle

This lab runs deterministically so tests do not require live model access. Prompt assets are still versioned to show how the same workflow would govern LLM-backed agents in production.

Prompt changes require:

- version bump
- changelog entry
- linked eval dataset
- rollback path
- regression run for safety, grounding, and schema validity
