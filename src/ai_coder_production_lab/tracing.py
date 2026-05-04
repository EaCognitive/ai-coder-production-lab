from __future__ import annotations

import json
import re
import time
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from ai_coder_production_lab.domain import TraceAttribute, TraceEvent


@dataclass(frozen=True)
class TraceRecord:
    trace_id: str
    ticket_id: str
    operation: str
    status: str
    started_at: float
    attributes: Mapping[str, TraceAttribute] | None = None
    parent_span_id: str | None = None


class JsonlTraceRecorder:
    """Tiny OpenTelemetry-style recorder for local demos and tests."""

    def __init__(self, output_path: Path | None = None) -> None:
        self._output_path = output_path
        self.events: list[TraceEvent] = []
        self._redaction_patterns = (
            re.compile(r"(?i)api[_-]?key\s*[:=]\s*\S+"),
            re.compile(r"(?i)license[_-]?key\s*[:=]\s*\S+"),
            re.compile(r"(?i)access[_-]?token\s*[:=]\s*\S+"),
        )

    def record(self, record: TraceRecord) -> TraceEvent:
        event = TraceEvent(
            trace_id=record.trace_id,
            span_id=str(uuid.uuid4()),
            parent_span_id=record.parent_span_id,
            ticket_id=record.ticket_id,
            operation=record.operation,
            status=record.status,
            latency_ms=round((time.perf_counter() - record.started_at) * 1000, 3),
            attributes=self._redact_attributes(dict(record.attributes or {})),
        )
        self.events.append(event)
        if self._output_path is not None:
            self._output_path.parent.mkdir(parents=True, exist_ok=True)
            with self._output_path.open("a", encoding="utf-8") as handle:
                handle.write(event.model_dump_json() + "\n")
        return event

    def _redact_attributes(
        self, attributes: dict[str, TraceAttribute]
    ) -> dict[str, TraceAttribute]:
        redacted: dict[str, TraceAttribute] = {}
        for key, value in attributes.items():
            if isinstance(value, str):
                redacted[key] = self._redact_string(value)
            else:
                redacted[key] = value
        return redacted

    def _redact_string(self, value: str) -> str:
        redacted = value
        for pattern in self._redaction_patterns:
            redacted = pattern.sub("[REDACTED]", redacted)
        return redacted


def trace_to_jsonl(events: list[TraceEvent]) -> str:
    return "\n".join(json.dumps(event.model_dump(mode="json"), sort_keys=True) for event in events)
