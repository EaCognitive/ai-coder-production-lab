from __future__ import annotations

from ai_coder_production_lab.domain import (
    Priority,
    RetrievedSource,
    SafetyFlag,
    SupportTicket,
    TicketCategory,
    TicketClassification,
    TicketMetadata,
)

_CATEGORY_MARKERS = (
    (TicketCategory.LICENSING, ("license", "activation", "seat", "offline")),
    (TicketCategory.INSTALLATION, ("install", "installer", "setup", "runtime", ".net")),
    (TicketCategory.RUNTIME_ERROR, ("crash", "exception", "err-", "wscad-", "cannot start")),
    (TicketCategory.CONFIGURATION, ("settings", "configuration", "profile", "preferences")),
    (TicketCategory.UPDATE_MIGRATION, ("update", "migration", "upgrade")),
)


def classify_ticket(
    ticket: SupportTicket,
    retrieved_sources: list[RetrievedSource],
    safety_flags: list[SafetyFlag],
) -> TicketClassification:
    text = f"{ticket.text} {ticket.metadata.error_code or ''}".lower()
    category = _category_for(text=text, safety_flags=safety_flags)
    priority = _priority_for(text=text, category=category, safety_flags=safety_flags)
    missing_metadata = _missing_metadata(category, ticket.metadata)
    source_score = max((source.relevance_score for source in retrieved_sources), default=0.0)
    category_score = 0.9 if category is not TicketCategory.UNKNOWN else 0.35
    confidence = round(min(1.0, 0.55 * category_score + 0.45 * source_score), 3)

    return TicketClassification(
        category=category,
        priority=priority,
        confidence=confidence,
        rationale=_rationale(category=category, priority=priority, source_score=source_score),
        missing_metadata=missing_metadata,
        clarification_required=bool(missing_metadata),
    )


def _category_for(*, text: str, safety_flags: list[SafetyFlag]) -> TicketCategory:
    if safety_flags:
        return TicketCategory.SECURITY_OR_POLICY
    for category, markers in _CATEGORY_MARKERS:
        if any(term in text for term in markers):
            return category
    return TicketCategory.UNKNOWN


def _priority_for(
    *, text: str, category: TicketCategory, safety_flags: list[SafetyFlag]
) -> Priority:
    if safety_flags:
        return Priority.HIGH
    high_terms = (
        "cannot activate",
        "cannot start",
        "blocked",
        "production down",
        "license expired",
        "security",
    )
    if category in {TicketCategory.LICENSING, TicketCategory.ACTIVATION} and any(
        term in text for term in high_terms
    ):
        return Priority.HIGH
    if category in {TicketCategory.RUNTIME_ERROR, TicketCategory.INSTALLATION}:
        return Priority.MEDIUM
    if category is TicketCategory.UNKNOWN:
        return Priority.MEDIUM
    return Priority.LOW


def _missing_metadata(category: TicketCategory, metadata: TicketMetadata) -> list[str]:
    required = ["product", "product_version"]
    if category in {
        TicketCategory.INSTALLATION,
        TicketCategory.RUNTIME_ERROR,
        TicketCategory.CONFIGURATION,
        TicketCategory.UPDATE_MIGRATION,
    }:
        required.append("operating_system")
    if category in {TicketCategory.LICENSING, TicketCategory.ACTIVATION}:
        required.extend(["license_type", "online"])
    if category in {TicketCategory.INSTALLATION, TicketCategory.RUNTIME_ERROR}:
        required.append("error_code")
    if category is TicketCategory.UNKNOWN:
        required.extend(["operating_system", "error_code"])

    return [field for field in required if metadata.value_for(field) in {None, ""}]


def _rationale(*, category: TicketCategory, priority: Priority, source_score: float) -> str:
    if category is TicketCategory.SECURITY_OR_POLICY:
        return "Ticket contains a safety or policy signal that must be handled before diagnosis."
    if category is TicketCategory.UNKNOWN:
        return "Ticket did not contain enough specific evidence to classify beyond unknown."
    return (
        f"Classified as {category.value} with {priority.value} priority; "
        f"top retrieval relevance was {source_score:.2f}."
    )
