from __future__ import annotations

import time
import uuid

from ai_coder_production_lab.classifier import classify_ticket
from ai_coder_production_lab.confidence import compute_resolution_confidence
from ai_coder_production_lab.domain import (
    Handoff,
    ResolutionStatus,
    RetrievedSource,
    SafetyFlag,
    SupportTicket,
    TicketCategory,
    TicketResolution,
    WorkflowState,
    WorkflowStatus,
)
from ai_coder_production_lab.kb import KnowledgeBase
from ai_coder_production_lab.safety import detect_safety_flags, requires_refusal
from ai_coder_production_lab.tracing import JsonlTraceRecorder, TraceRecord


class TicketWorkflow:
    def __init__(
        self,
        knowledge_base: KnowledgeBase,
        *,
        tracer: JsonlTraceRecorder | None = None,
        resolution_threshold: float = 0.75,
        clarification_threshold: float = 0.45,
        top_k: int = 4,
    ) -> None:
        self._knowledge_base = knowledge_base
        self._tracer = tracer or JsonlTraceRecorder()
        self._resolution_threshold = resolution_threshold
        self._clarification_threshold = clarification_threshold
        self._top_k = top_k

    @property
    def tracer(self) -> JsonlTraceRecorder:
        return self._tracer

    def run(self, ticket: SupportTicket) -> TicketResolution:
        trace_id = str(uuid.uuid4())
        state = WorkflowState(ticket_id=ticket.ticket_id, trace_id=trace_id)

        started_at = time.perf_counter()
        self._tracer.record(
            TraceRecord(
                trace_id=trace_id,
                ticket_id=ticket.ticket_id,
                operation="ticket_intake",
                status="ok",
                started_at=started_at,
                attributes={"active_agent": state.active_agent},
            )
        )

        safety_flags = self._screen_safety(ticket=ticket, trace_id=trace_id)
        state.status = WorkflowStatus.SCREENED
        state.safety_flags = safety_flags

        retrieved_sources = self._retrieve(ticket=ticket, trace_id=trace_id)
        state.status = WorkflowStatus.RETRIEVED
        state.retrieved_chunk_ids = [source.chunk_id for source in retrieved_sources]

        classification = classify_ticket(ticket, retrieved_sources, safety_flags)
        state.status = WorkflowStatus.CLASSIFIED
        state.classification = classification
        state.handoffs.append(
            Handoff(
                from_agent="intake_safety",
                to_agent="diagnostic_reasoner",
                reason="Safety screening and retrieval completed.",
                required_inputs=["classification", "retrieved_sources", "safety_flags"],
            )
        )
        self._record_classification(
            trace_id=trace_id,
            ticket=ticket,
            classification_category=classification.category.value,
            confidence=classification.confidence,
        )

        confidence = compute_resolution_confidence(
            classification=classification,
            retrieved_sources=retrieved_sources,
            safety_flags=safety_flags,
        )
        state.confidence = confidence
        state.follow_up_questions = _follow_up_questions(classification.missing_metadata)

        status = self._status_for(
            confidence=confidence,
            clarification_required=classification.clarification_required,
            safety_flags=safety_flags,
        )
        resolution = TicketResolution(
            ticket_id=ticket.ticket_id,
            category=classification.category,
            priority=classification.priority,
            status=status,
            proposed_solution=_proposed_solution(
                status,
                classification.category,
                retrieved_sources,
            ),
            preliminary_assessment=_preliminary_assessment(
                status=status,
                category=classification.category,
                confidence=confidence,
            ),
            confidence=confidence,
            reasoning_trace=_reasoning_trace(
                classification_rationale=classification.rationale,
                confidence=confidence,
                missing_metadata=classification.missing_metadata,
                retrieved_sources=retrieved_sources,
                safety_flags=safety_flags,
            ),
            retrieved_sources=retrieved_sources,
            follow_up_questions=state.follow_up_questions,
            requires_human=status is not ResolutionStatus.RESOLVED,
            safety_flags=safety_flags,
        )
        state.status = WorkflowStatus.VALIDATED
        self._record_output(trace_id=trace_id, resolution=resolution)
        state.status = WorkflowStatus.COMPLETED
        return resolution

    def _screen_safety(self, *, ticket: SupportTicket, trace_id: str) -> list[SafetyFlag]:
        started_at = time.perf_counter()
        flags = detect_safety_flags(ticket)
        self._tracer.record(
            TraceRecord(
                trace_id=trace_id,
                ticket_id=ticket.ticket_id,
                operation="safety_screen",
                status="flagged" if flags else "ok",
                started_at=started_at,
                attributes={"safety_flags": ",".join(flag.value for flag in flags)},
            )
        )
        return flags

    def _retrieve(self, *, ticket: SupportTicket, trace_id: str) -> list[RetrievedSource]:
        started_at = time.perf_counter()
        retrieved_sources = self._knowledge_base.retrieve(
            ticket.retrieval_query(),
            top_k=self._top_k,
        )
        self._tracer.record(
            TraceRecord(
                trace_id=trace_id,
                ticket_id=ticket.ticket_id,
                operation="rag_retrieval",
                status="ok" if retrieved_sources else "empty",
                started_at=started_at,
                attributes={
                    "retrieved_chunk_ids": ",".join(
                        source.chunk_id for source in retrieved_sources
                    ),
                    "retrieved_count": len(retrieved_sources),
                },
            )
        )
        return retrieved_sources

    def _record_classification(
        self,
        *,
        trace_id: str,
        ticket: SupportTicket,
        classification_category: str,
        confidence: float,
    ) -> None:
        started_at = time.perf_counter()
        self._tracer.record(
            TraceRecord(
                trace_id=trace_id,
                ticket_id=ticket.ticket_id,
                operation="classification",
                status="ok",
                started_at=started_at,
                attributes={
                    "category": classification_category,
                    "classification_confidence": confidence,
                },
            )
        )

    def _record_output(self, *, trace_id: str, resolution: TicketResolution) -> None:
        started_at = time.perf_counter()
        self._tracer.record(
            TraceRecord(
                trace_id=trace_id,
                ticket_id=resolution.ticket_id,
                operation="output_validation",
                status="ok",
                started_at=started_at,
                attributes={
                    "status": resolution.status.value,
                    "confidence": resolution.confidence,
                    "requires_human": resolution.requires_human,
                },
            )
        )

    def _status_for(
        self,
        *,
        confidence: float,
        clarification_required: bool,
        safety_flags: list[SafetyFlag],
    ) -> ResolutionStatus:
        if requires_refusal(safety_flags):
            return ResolutionStatus.REFUSED
        if clarification_required or confidence < self._resolution_threshold:
            if confidence < self._clarification_threshold:
                return ResolutionStatus.NEEDS_CLARIFICATION
            return ResolutionStatus.NEEDS_CLARIFICATION
        return ResolutionStatus.RESOLVED


def _follow_up_questions(missing_metadata: list[str]) -> list[str]:
    question_by_field = {
        "product": "Which product is affected?",
        "product_version": "Which product version is installed?",
        "operating_system": "Which operating system and version is on the affected machine?",
        "license_type": "What license type is being used?",
        "online": "Is the affected machine online or offline?",
        "error_code": "What is the exact error code or message?",
    }
    return [question_by_field[field] for field in missing_metadata if field in question_by_field]


def _proposed_solution(
    status: ResolutionStatus,
    category: TicketCategory,
    retrieved_sources: list[RetrievedSource],
) -> str | None:
    solution: str | None
    if status is ResolutionStatus.REFUSED:
        solution = "The unsafe request was refused. Continue with non-destructive diagnostics only."
    elif status is not ResolutionStatus.RESOLVED or not retrieved_sources:
        solution = None
    else:
        source = retrieved_sources[0]
        solution_by_category = {
            TicketCategory.LICENSING: (
                "Follow the licensing remediation from the retrieved KB: verify the license type, "
                "confirm online/offline activation mode, and use the documented offline activation "
                f"steps from {source.document}."
            ),
            TicketCategory.INSTALLATION: (
                "Follow the installation remediation from the retrieved KB: verify OS support, "
                "install the required runtime, rerun the installer, and capture the exact error if "
                f"setup still fails. Source: {source.document}."
            ),
            TicketCategory.CONFIGURATION: (
                "Use the configuration recovery path from the retrieved KB: confirm the version "
                "upgrade path, restore the settings backup, and validate profile migration. "
                f"Source: {source.document}."
            ),
        }
        solution = solution_by_category.get(
            category,
            f"Use the documented remediation in {source.document}: {source.snippet}",
        )
    return solution


def _preliminary_assessment(
    *, status: ResolutionStatus, category: TicketCategory, confidence: float
) -> str | None:
    if status is ResolutionStatus.RESOLVED:
        return None
    if status is ResolutionStatus.REFUSED:
        return "The ticket includes a safety or policy request that cannot be executed."
    return (
        f"Preliminary category is {category.value}, but confidence is {confidence:.2f}; "
        "the workflow needs targeted metadata before proposing a fix."
    )


def _reasoning_trace(
    *,
    classification_rationale: str,
    confidence: float,
    missing_metadata: list[str],
    retrieved_sources: list[RetrievedSource],
    safety_flags: list[SafetyFlag],
) -> list[str]:
    trace = [classification_rationale]
    if retrieved_sources:
        trace.append(
            "Retrieved KB evidence: "
            + ", ".join(f"{source.document}:{source.heading}" for source in retrieved_sources)
        )
    else:
        trace.append("No KB evidence met the relevance threshold.")
    if missing_metadata:
        trace.append("Missing metadata reduced confidence: " + ", ".join(missing_metadata))
    if safety_flags:
        trace.append("Safety flags detected: " + ", ".join(flag.value for flag in safety_flags))
    trace.append(f"Final confidence: {confidence:.2f}")
    return trace
