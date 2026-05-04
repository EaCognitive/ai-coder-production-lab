from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from ai_coder_production_lab.domain import SupportTicket, TicketMetadata
from ai_coder_production_lab.evals import load_eval_cases, run_regression
from ai_coder_production_lab.kb import KnowledgeBase
from ai_coder_production_lab.tracing import JsonlTraceRecorder
from ai_coder_production_lab.workflow import TicketWorkflow


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    repo_root = Path(__file__).resolve().parents[2]
    kb = KnowledgeBase.from_path(repo_root / "knowledge_base")
    tracer = JsonlTraceRecorder(output_path=args.trace_output)
    workflow = TicketWorkflow(kb, tracer=tracer)

    if args.command == "demo":
        ticket = SupportTicket(
            ticket_id="DEMO-001",
            text="Offline machine cannot activate license after reinstall. Error WSCAD-510.",
            metadata=TicketMetadata(
                product="WSCAD ELECTRIX",
                product_version="2026",
                operating_system="Windows 11",
                license_type="offline",
                online=False,
                error_code="WSCAD-510",
            ),
        )
        print(workflow.run(ticket).model_dump_json(indent=2))
        return 0

    cases = load_eval_cases(args.eval_file)
    report = run_regression(workflow, cases)
    print(report.model_dump_json(indent=2))
    return 0 if report.passed else 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the AI coder production lab workflow.")
    parser.add_argument(
        "--trace-output",
        type=Path,
        default=None,
        help="Optional JSONL trace output path.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("demo")
    eval_parser = subparsers.add_parser("eval")
    eval_parser.add_argument(
        "--eval-file",
        type=Path,
        default=Path("tests/fixtures/eval_cases.jsonl"),
    )
    return parser
