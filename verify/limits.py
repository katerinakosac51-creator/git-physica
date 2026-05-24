"""Verify a `reduces_to` limiting-case claim symbolically."""
from __future__ import annotations
import sympy
from .record import ReducesTo
from .result import CheckResult


def _apply(rt: ReducesTo) -> sympy.Expr:
    p = rt.params
    expr = sympy.sympify(p["expr"])
    if rt.method == "series":
        var = sympy.Symbol(p["var"])
        ser = expr.series(var, p.get("point", 0), p.get("order", 2))
        return ser.removeO()
    if rt.method == "limit":
        var = sympy.Symbol(p["var"])
        return sympy.limit(expr, var, p.get("point", 0))
    if rt.method == "subs":
        subs = {sympy.Symbol(k): sympy.sympify(v)
                for k, v in p["subs"].items()}
        return expr.subs(subs)
    raise ValueError(f"unknown reduces_to method: {rt.method!r}")


def check_limit(rt: ReducesTo) -> CheckResult:
    try:
        got = _apply(rt)
    except Exception as exc:  # surface as a failed check, not a crash
        return CheckResult(f"limit->{rt.target}", False, f"error: {exc}")
    expect = sympy.sympify(rt.expect)
    if sympy.simplify(got - expect) == 0:
        return CheckResult(f"limit->{rt.target}", True, f"{got} == {expect}")
    return CheckResult(f"limit->{rt.target}", False,
                       f"got {got}, expected {expect}")
