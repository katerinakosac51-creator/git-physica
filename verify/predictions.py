"""Numeric prediction-vs-observation check."""
from __future__ import annotations
import sympy
from .record import Prediction
from .registry import Registry
from .result import CheckResult


def _evaluate(compute: str, reg: Registry) -> float:
    expr = sympy.sympify(compute)
    subs = {sympy.Symbol(k): v for k, v in reg.constants.items()}
    missing = {str(s) for s in expr.free_symbols} - set(reg.constants)
    if missing:
        raise ValueError(f"prediction uses unknown constants: {sorted(missing)}")
    return float(expr.subs(subs))


def check_prediction(pred: Prediction, reg: Registry) -> CheckResult:
    name = f"prediction:{pred.name}"
    if pred.observation not in reg.observations:
        return CheckResult(name, False, f"unknown observation {pred.observation!r}")
    obs = reg.observations[pred.observation]
    try:
        value = _evaluate(pred.compute, reg)
    except Exception as exc:
        return CheckResult(name, False, f"error: {exc}")

    diff = abs(value - obs.value)
    if pred.status == "pass":
        ok = diff <= obs.tolerance
        return CheckResult(name, ok,
                           f"computed {value:.4g} vs observed {obs.value:.4g} "
                           f"(|Δ|={diff:.4g}, tol={obs.tolerance:.4g})")
    if pred.status == "known_gap":
        # The discrepancy must EXIST and match the documented gap magnitude.
        ok = abs(diff - pred.gap) <= obs.tolerance
        return CheckResult(name, ok,
                           f"computed {value:.4g} vs observed {obs.value:.4g} "
                           f"-> gap {diff:.4g} (expected {pred.gap:.4g})")
    return CheckResult(name, False, f"unknown status {pred.status!r}")
