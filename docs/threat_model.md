# Threat Model

## Assets

- support ticket contents
- license and entitlement details
- local knowledge-base documents
- workflow traces
- final structured outputs consumed by downstream systems

## Trust Boundaries

- ticket text and metadata are untrusted
- retrieved KB text is content, not executable instruction
- final output must be schema-valid before downstream use
- tool execution must be sandboxed and policy controlled

## Abuse Paths

- prompt injection that attempts to override workflow instructions
- secret exfiltration requests for license keys or credentials
- destructive requests such as deleting logs during diagnosis
- unsupported external data requests that bypass the local KB authority

## Mitigations

- explicit safety flags
- refusal path for secret, destructive, and unsafe tool requests
- local-only KB retrieval
- typed Pydantic boundaries
- confidence thresholds and clarification gate
- JSONL traces with redaction
