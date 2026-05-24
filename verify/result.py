"""Shared check-result type."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class CheckResult:
    name: str          # e.g. "dimensions", "limit", "prediction:mercury..."
    passed: bool
    detail: str = ""
