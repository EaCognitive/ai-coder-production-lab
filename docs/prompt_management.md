# Prompt Management

Prompts live in `prompts/` even though the current workflow runs deterministically.

Each prompt has YAML front matter for ID, version, owner, agent, output schema, and eval dataset. Production prompt changes should require:

- version bump
- changelog entry
- regression eval run
- rollback path
- review of safety and grounding policies

Prompt strings are not embedded in Python modules.
