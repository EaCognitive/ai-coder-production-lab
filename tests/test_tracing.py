from __future__ import annotations

from pathlib import Path

from ai_coder_production_lab.domain import SupportTicket, TicketMetadata
from ai_coder_production_lab.kb import KnowledgeBase
from ai_coder_production_lab.tracing import JsonlTraceRecorder
from ai_coder_production_lab.workflow import TicketWorkflow


def test_workflow_emits_jsonl_trace(tmp_path: Path, knowledge_base: KnowledgeBase) -> None:
    trace_path = tmp_path / "trace.jsonl"
    workflow = TicketWorkflow(knowledge_base, tracer=JsonlTraceRecorder(output_path=trace_path))
    ticket = SupportTicket(
        ticket_id="TRACE-001",
        text="Installer fails with ERR-1402 and says the .NET runtime is missing.",
        metadata=TicketMetadata(
            product="WSCAD ELECTRIX",
            product_version="2026",
            operating_system="Windows 11",
            error_code="ERR-1402",
        ),
    )

    workflow.run(ticket)

    trace = trace_path.read_text(encoding="utf-8")
    assert "ticket_intake" in trace
    assert "rag_retrieval" in trace
    assert "output_validation" in trace
