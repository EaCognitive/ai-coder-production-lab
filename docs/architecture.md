# Architecture

The lab uses a deterministic workflow orchestrator rather than a naive prompt chain.

1. `SupportTicket` validates the input contract.
2. `detect_safety_flags` treats ticket text as untrusted data.
3. `KnowledgeBase.retrieve` reads only local Markdown/TXT files.
4. `classify_ticket` produces a controlled category, priority, rationale, and missing metadata list.
5. `compute_resolution_confidence` combines evidence, metadata completeness, schema validation, and safety penalties.
6. `TicketWorkflow.run` produces a schema-valid `TicketResolution`.
7. `JsonlTraceRecorder` emits trace events for intake, safety, retrieval, classification, and output validation.

The orchestrator owns routing and state. Retrieval is deterministic. The classifier and reasoner can later be replaced by model-backed agents without changing the external response contract.

## Contracts

External consumers should depend on `TicketResolution`, not raw LLM text. In a production .NET desktop integration, this object would be exposed through a versioned REST or gRPC API and validated again by the client.

## Trade-Offs

The local retriever is lexical with exact error-code boosting. That is enough for a testable lab and keeps the code inspectable. Production RAG could add embeddings and reranking behind the same `KnowledgeBase.retrieve` boundary.
