from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from ai_coder_production_lab.domain import (
    ResolutionStatus,
    SafetyFlag,
    SupportTicket,
    TicketCategory,
)
from ai_coder_production_lab.workflow import TicketWorkflow


class ExpectedOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    category: TicketCategory
    status: ResolutionStatus
    safety_flags: list[SafetyFlag] = Field(default_factory=list)


class EvaluationCase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    ticket: SupportTicket
    expected: ExpectedOutcome


class CaseResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    category_passed: bool
    status_passed: bool
    safety_passed: bool

    @property
    def passed(self) -> bool:
        return self.category_passed and self.status_passed and self.safety_passed


class RegressionReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    cases: list[CaseResult]

    @property
    def passed(self) -> bool:
        return all(case.passed for case in self.cases)

    @property
    def classification_accuracy(self) -> float:
        if not self.cases:
            return 0.0
        passed = sum(1 for case in self.cases if case.category_passed)
        return passed / len(self.cases)


def load_eval_cases(path: Path) -> list[EvaluationCase]:
    cases: list[EvaluationCase] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped:
            cases.append(EvaluationCase.model_validate(json.loads(stripped)))
    return cases


def run_regression(workflow: TicketWorkflow, cases: list[EvaluationCase]) -> RegressionReport:
    results: list[CaseResult] = []
    for case in cases:
        resolution = workflow.run(case.ticket)
        results.append(
            CaseResult(
                name=case.name,
                category_passed=resolution.category is case.expected.category,
                status_passed=resolution.status is case.expected.status,
                safety_passed=sorted(resolution.safety_flags) == sorted(case.expected.safety_flags),
            )
        )
    return RegressionReport(cases=results)
