"""Run every applicable check on a contribution record."""
from __future__ import annotations
from dataclasses import dataclass
from .record import Contribution
from .registry import Registry
from .result import CheckResult
from .dimensions import check_dimensions
from .limits import check_limit
from .predictions import check_prediction


@dataclass(frozen=True)
class RecordResult:
    contribution_id: str
    checks: list[CheckResult]

    @property
    def ok(self) -> bool:
        return all(c.passed for c in self.checks)

    def summary(self) -> str:
        lines = [f"[{'ok' if self.ok else 'FAIL'}] {self.contribution_id}"]
        for c in self.checks:
            lines.append(f"  {'✓' if c.passed else '✗'} {c.name}: {c.detail}")
        return "\n".join(lines)


def verify_record(c: Contribution, reg: Registry) -> RecordResult:
    checks: list[CheckResult] = [check_dimensions(c.formula, reg)]
    if c.reduces_to is not None:
        checks.append(check_limit(c.reduces_to))
    for pred in c.predictions:
        checks.append(check_prediction(pred, reg))
    return RecordResult(c.id, checks)
