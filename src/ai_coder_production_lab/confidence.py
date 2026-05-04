from __future__ import annotations

from ai_coder_production_lab.domain import RetrievedSource, SafetyFlag, TicketClassification


def compute_resolution_confidence(
    *,
    classification: TicketClassification,
    retrieved_sources: list[RetrievedSource],
    safety_flags: list[SafetyFlag],
    output_validation_score: float = 1.0,
) -> float:
    retrieval_score = max((source.relevance_score for source in retrieved_sources), default=0.0)
    metadata_completeness = _metadata_completeness(classification.missing_metadata)
    evidence_agreement = 1.0 if retrieved_sources else 0.0
    tool_success = 1.0
    safety_penalty = 0.35 if safety_flags else 0.0

    confidence = (
        0.30 * retrieval_score
        + 0.20 * classification.confidence
        + 0.15 * metadata_completeness
        + 0.15 * evidence_agreement
        + 0.10 * tool_success
        + 0.10 * output_validation_score
        - safety_penalty
    )
    return round(max(0.0, min(1.0, confidence)), 3)


def _metadata_completeness(missing_metadata: list[str]) -> float:
    if not missing_metadata:
        return 1.0
    return max(0.0, 1.0 - 0.18 * len(missing_metadata))
