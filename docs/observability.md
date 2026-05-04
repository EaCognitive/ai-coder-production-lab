# Observability

`JsonlTraceRecorder` emits local OpenTelemetry-style events with:

- `trace_id`
- `span_id`
- `ticket_id`
- operation
- status
- latency
- selected attributes

Production deployment should export OpenTelemetry traces, metrics, and structured logs to Azure Monitor Application Insights or an equivalent backend. Secrets and license keys must be redacted before telemetry export.

Current traced operations:

- `ticket_intake`
- `safety_screen`
- `rag_retrieval`
- `classification`
- `output_validation`
