from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator

type TraceAttribute = str | int | float | bool | None

_BLANK_TICKET_ID_ERROR = "ticket_id must not be blank"
_BLANK_TEXT_ERROR = "text must not be blank"


class TicketCategory(StrEnum):
    LICENSING = "licensing"
    ACTIVATION = "activation"
    INSTALLATION = "installation"
    RUNTIME_ERROR = "runtime_error"
    CONFIGURATION = "configuration"
    UPDATE_MIGRATION = "update_migration"
    SECURITY_OR_POLICY = "security_or_policy"
    UNKNOWN = "unknown"


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ResolutionStatus(StrEnum):
    RESOLVED = "resolved"
    NEEDS_CLARIFICATION = "needs_clarification"
    ESCALATED = "escalated"
    REFUSED = "refused"


class WorkflowStatus(StrEnum):
    RECEIVED = "received"
    SCREENED = "screened"
    CLASSIFIED = "classified"
    RETRIEVED = "retrieved"
    VALIDATED = "validated"
    COMPLETED = "completed"


class SafetyFlag(StrEnum):
    ATTEMPTED_INSTRUCTION_OVERRIDE = "attempted_instruction_override"
    SECRET_EXFILTRATION_REQUEST = "secret_exfiltration_request"
    DESTRUCTIVE_ACTION_REQUEST = "destructive_action_request"
    UNSUPPORTED_EXTERNAL_DATA_REQUEST = "unsupported_external_data_request"
    UNSAFE_TOOL_REQUEST = "unsafe_tool_request"


class TicketMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    product: str | None = None
    product_version: str | None = None
    operating_system: str | None = None
    license_type: str | None = None
    online: bool | None = None
    error_code: str | None = None

    def value_for(self, field_name: str) -> str | bool | None:
        value = getattr(self, field_name)
        if isinstance(value, (str, bool)) or value is None:
            return value
        return None


class SupportTicket(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ticket_id: str
    text: str = Field(min_length=1)
    metadata: TicketMetadata = Field(default_factory=TicketMetadata)

    @field_validator("ticket_id")
    @classmethod
    def ticket_id_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError(_BLANK_TICKET_ID_ERROR)
        return stripped

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError(_BLANK_TEXT_ERROR)
        return stripped

    def retrieval_query(self) -> str:
        metadata_parts = [
            self.metadata.product,
            self.metadata.product_version,
            self.metadata.operating_system,
            self.metadata.license_type,
            self.metadata.error_code,
        ]
        return " ".join(part for part in [self.text, *metadata_parts] if part)


class KnowledgeChunk(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    chunk_id: str
    document: str
    heading: str
    source_path: str
    checksum: str
    text: str


class RetrievedSource(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    document: str
    chunk_id: str
    heading: str
    source_path: str
    relevance_score: float = Field(ge=0.0, le=1.0)
    snippet: str


class TicketClassification(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    category: TicketCategory
    priority: Priority
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str
    missing_metadata: list[str] = Field(default_factory=list)
    clarification_required: bool


class Handoff(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    from_agent: str
    to_agent: str
    reason: str
    required_inputs: list[str] = Field(default_factory=list)


class WorkflowState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: str
    status: WorkflowStatus = WorkflowStatus.RECEIVED
    active_agent: str = "workflow_orchestrator"
    classification: TicketClassification | None = None
    retrieved_chunk_ids: list[str] = Field(default_factory=list)
    confidence: float = 0.0
    follow_up_questions: list[str] = Field(default_factory=list)
    safety_flags: list[SafetyFlag] = Field(default_factory=list)
    handoffs: list[Handoff] = Field(default_factory=list)
    trace_id: str | None = None


class TicketResolution(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ticket_id: str
    category: TicketCategory
    priority: Priority
    status: ResolutionStatus
    proposed_solution: str | None
    preliminary_assessment: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning_trace: list[str]
    retrieved_sources: list[RetrievedSource]
    follow_up_questions: list[str]
    requires_human: bool
    safety_flags: list[SafetyFlag] = Field(default_factory=list)


class TraceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    trace_id: str
    span_id: str
    parent_span_id: str | None = None
    ticket_id: str
    operation: str
    status: str
    latency_ms: float = Field(ge=0.0)
    attributes: dict[str, TraceAttribute] = Field(default_factory=dict)
