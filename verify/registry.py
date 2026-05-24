"""Loads physical_data.yaml and parses dimension strings into SymPy dims."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import re
import yaml
from sympy.physics.units import mass, length, time, current, temperature
from sympy.physics.units.dimensions import Dimension

_BASE = {"M": mass, "L": length, "T": time, "I": current, "K": temperature}


def parse_dimension(spec: str) -> Dimension:
    """Parse e.g. 'L^3 M^-1 T^-2' or '1' into a SymPy Dimension."""
    spec = spec.strip()
    if spec in ("1", ""):
        return Dimension(1)
    result = Dimension(1)
    for token in spec.split():
        m = re.fullmatch(r"([MLTIK])(?:\^(-?\d+))?", token)
        if not m:
            raise ValueError(f"bad dimension token: {token!r}")
        base = _BASE[m.group(1)]
        exp = int(m.group(2)) if m.group(2) else 1
        result = result * base**exp
    return result


@dataclass(frozen=True)
class Observation:
    value: float
    tolerance: float


@dataclass(frozen=True)
class Registry:
    symbol_dims: dict[str, str]
    constants: dict[str, float]
    observations: dict[str, Observation]


def load_registry(path: str | Path) -> Registry:
    raw = yaml.safe_load(Path(path).read_text())
    obs = {k: Observation(float(v["value"]), float(v["tolerance"]))
           for k, v in raw["observations"].items()}
    consts = {k: float(v) for k, v in raw["constants"].items()}
    return Registry(dict(raw["symbols"]), consts, obs)
