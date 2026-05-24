"""Dimensional-homogeneity check for a formula."""
from __future__ import annotations
import sympy
from sympy.physics.units.systems.si import dimsys_SI
from .record import Formula
from .registry import Registry, parse_dimension
from .result import CheckResult


def check_dimensions(formula: Formula, reg: Registry) -> CheckResult:
    expr = sympy.sympify(formula.sympy)
    subs = {}
    for sym in formula.symbols:
        if sym not in reg.symbol_dims:
            return CheckResult("dimensions", False,
                               f"no dimension declared for symbol {sym!r}")
        subs[sympy.Symbol(sym)] = parse_dimension(reg.symbol_dims[sym])
    actual = expr.subs(subs)
    expected = parse_dimension(formula.dimensions)
    got = dimsys_SI.get_dimensional_dependencies(actual)
    want = dimsys_SI.get_dimensional_dependencies(expected)
    if got == want:
        return CheckResult("dimensions", True, f"{formula.dimensions}")
    return CheckResult("dimensions", False,
                       f"expected {want}, got {got}")
