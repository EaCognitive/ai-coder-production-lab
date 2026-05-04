from __future__ import annotations

from pathlib import Path

from ai_coder_production_lab.evals import load_eval_cases, run_regression
from ai_coder_production_lab.kb import KnowledgeBase
from ai_coder_production_lab.workflow import TicketWorkflow


def test_regression_eval_cases_pass(repo_root: Path, knowledge_base: KnowledgeBase) -> None:
    cases = load_eval_cases(repo_root / "tests" / "fixtures" / "eval_cases.jsonl")
    report = run_regression(TicketWorkflow(knowledge_base), cases)

    assert report.passed
    assert report.classification_accuracy == 1.0
