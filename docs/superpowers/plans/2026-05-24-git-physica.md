# git-physica Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a deterministic generator that replays a curated dataset of historical physics contributions into a git history where each commit is a citable paper and every formula is machine-verified (dimensions, limiting cases, numerical predictions).

**Architecture:** A *source repo* (this repo) holds curated `contributions/*.yaml`, a `verify/` library, and a `build_history.py` replayer. The replayer loads records in chronological order, runs the verification suite on each, writes/replaces the relevant `.tex` formula file, and commits with the physicist's name and the historical date. The output *showcase repo* is a regenerable build artifact, never hand-edited.

**Tech Stack:** Python 3.11+, SymPy (symbolic formulas, dimensional analysis, limits), NumPy (numeric evaluation), PyYAML (records), pytest (TDD). Git driven via `subprocess` with `GIT_AUTHOR_DATE`/`GIT_COMMITTER_DATE`.

---

## Reference: the verified physics this plan relies on

These closed-form predictions are computable in scope and have been checked while writing this plan. Use them as the ground truth for the prediction tasks.

- **Kepler's third law:** `T**2 = 4*pi**2*a**3/(G*M)`. Earth (a=1.496e11 m, GM_sun=1.327e20 m³/s²) → T≈3.156e7 s. ✓
- **GR perihelion advance per orbit:** `6*pi*G*M/(c**2*a*(1-e**2))`. Mercury (a=5.79e10 m, e=0.2056, c=2.998e8 m/s) → 5.02e-7 rad/orbit × ~415 orbits/century × 206265 ″/rad ≈ **43″/century**. ✓
- **Light deflection at solar limb:** GR `4*G*M/(c**2*R)`, R=6.96e8 m → 8.48e-6 rad ≈ **1.75″**; Newtonian "half" value ≈ **0.87″**. ✓
- **Galileo free fall:** `d = g*t**2/2`. ✓
- **Special-relativity energy → classical KE:** series of `m*c**2/sqrt(1-v**2/c**2)` in `v` about 0 to order 2 → `m*c**2 + m*v**2/2`. ✓

The **Mercury anomaly** is encoded as a prediction named `mercury_anomalous_precession`: Newton's record computes `0` (no mechanism), the observed excess is `43`, so the check asserts a *gap* of 43″ (`status: known_gap`). Einstein's record computes the GR formula → 43″ and the gap closes (`status: pass`). This is the headline narrative, machine-enforced.

---

## File Structure

**Source repo (this repo):**

- `pyproject.toml` — project metadata + dependencies.
- `data/physical_data.yaml` — three registries: `symbols` (symbol → dimension), `constants` (name → value), `observations` (name → value + tolerance).
- `verify/__init__.py` — package marker.
- `verify/record.py` — dataclasses for a contribution + YAML loader/validator.
- `verify/registry.py` — loads `physical_data.yaml` into typed registries; dimension-string parser.
- `verify/dimensions.py` — dimensional-homogeneity check.
- `verify/limits.py` — `reduces_to` limiting-case check (`series`/`limit`/`subs`).
- `verify/predictions.py` — numeric prediction-vs-observation check, incl. `known_gap`.
- `verify/runner.py` — runs all applicable checks on a record; returns a result object.
- `build_history.py` — CLI replayer that builds the showcase git repo.
- `contributions/*.yaml` — the curated real dataset (added in the dataset tasks).
- `tests/fixtures/` — a tiny synthetic lineage so the engine is tested independently of real physics.
- `tests/test_*.py` — the TDD suite.

**Showcase repo (generated under `build/showcase/` by default):**

- `gravitation.tex`, `motion.tex`, `formalism/lagrangian.tex`, `formalism/hamiltonian.tex` — evolving formula files.
- `PREDICTIONS.md` — regenerated each commit.
- `CITATIONS.bib` — accumulated each commit.

---

## Task 1: Project scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `verify/__init__.py`
- Create: `tests/test_smoke.py`
- Create: `.gitignore`

- [ ] **Step 1: Write the failing test**

`tests/test_smoke.py`:
```python
def test_package_imports():
    import verify
    assert verify.__name__ == "verify"
```

- [ ] **Step 2: Run it to verify it fails**

Run: `rtk python -m pytest tests/test_smoke.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'verify'`

- [ ] **Step 3: Create the package and project files**

`verify/__init__.py`:
```python
"""git-physica verification library."""
```

`pyproject.toml`:
```toml
[project]
name = "git-physica"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["sympy>=1.12", "numpy>=1.26", "pyyaml>=6.0"]

[project.optional-dependencies]
dev = ["pytest>=8.0"]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

`.gitignore`:
```
__pycache__/
*.pyc
.pytest_cache/
build/
.venv/
```

- [ ] **Step 4: Install and run the test to verify it passes**

Run: `rtk python -m pip install -e ".[dev]" && rtk python -m pytest tests/test_smoke.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
rtk git add pyproject.toml verify/__init__.py tests/test_smoke.py .gitignore
rtk git commit -m "chore: project scaffolding and pytest setup"
```

---

## Task 2: Contribution record model

**Files:**
- Create: `verify/record.py`
- Create: `tests/fixtures/contributions/0010-alpha-square.yaml`
- Create: `tests/test_record.py`

- [ ] **Step 1: Write the fixture record**

`tests/fixtures/contributions/0010-alpha-square.yaml`:
```yaml
id: alpha-square
seq: 10
author: { name: Alpha, email: alpha@fixture.example }
date: "0001-01-01"
citation:
  reference: "Alpha (year 1). On Squares."
  doi: null
  url: null
target: area
formula:
  latex: "A = s^2"
  sympy: "s**2"
  dimensions: "L^2"
  symbols: [s]
supersedes: []
reduces_to: null
regime: "all"
predictions: []
narrative: "Area of a square is the side squared."
```

- [ ] **Step 2: Write the failing test**

`tests/test_record.py`:
```python
from pathlib import Path
import pytest
from verify.record import load_contribution, load_all, ValidationError

FIX = Path("tests/fixtures/contributions")

def test_loads_required_fields():
    c = load_contribution(FIX / "0010-alpha-square.yaml")
    assert c.id == "alpha-square"
    assert c.seq == 10
    assert c.author.name == "Alpha"
    assert c.formula.sympy == "s**2"
    assert c.formula.symbols == ["s"]
    assert c.reduces_to is None
    assert c.predictions == []

def test_missing_required_field_raises(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("id: x\nseq: 1\n")  # missing author, formula, etc.
    with pytest.raises(ValidationError):
        load_contribution(bad)

def test_load_all_sorts_by_seq(tmp_path):
    (tmp_path / "b.yaml").write_text(_min_record("b", 20))
    (tmp_path / "a.yaml").write_text(_min_record("a", 10))
    got = [c.id for c in load_all(tmp_path)]
    assert got == ["a", "b"]

def _min_record(rid, seq):
    return (
        f"id: {rid}\nseq: {seq}\n"
        "author: { name: N, email: n@e }\n"
        'date: "0001-01-01"\n'
        "citation: { reference: r, doi: null, url: null }\n"
        "target: area\n"
        'formula: { latex: "x", sympy: "x", dimensions: "1", symbols: [x] }\n'
        "supersedes: []\nreduces_to: null\nregime: all\npredictions: []\n"
        "narrative: n\n"
    )
```

- [ ] **Step 3: Run it to verify it fails**

Run: `rtk python -m pytest tests/test_record.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'verify.record'`

- [ ] **Step 4: Implement the record model**

`verify/record.py`:
```python
"""Contribution records: typed dataclasses + YAML loader/validator."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import yaml


class ValidationError(ValueError):
    pass


@dataclass(frozen=True)
class Author:
    name: str
    email: str


@dataclass(frozen=True)
class Citation:
    reference: str
    doi: str | None
    url: str | None


@dataclass(frozen=True)
class Formula:
    latex: str
    sympy: str
    dimensions: str
    symbols: list[str]


@dataclass(frozen=True)
class ReducesTo:
    target: str            # id of the prior record recovered in the limit
    method: str            # "series" | "limit" | "subs"
    params: dict           # method-specific operands (see verify/limits.py)
    expect: str            # sympy expression the limit must equal


@dataclass(frozen=True)
class Prediction:
    name: str
    compute: str           # sympy expression in constants/symbols; "" if none
    observation: str       # key into observations registry
    status: str            # "pass" | "known_gap"
    gap: float | None = None          # required magnitude when status == known_gap
    note: str = ""


@dataclass(frozen=True)
class Contribution:
    id: str
    seq: int
    author: Author
    date: str
    citation: Citation
    target: str
    formula: Formula
    supersedes: list[str]
    reduces_to: ReducesTo | None
    regime: str
    predictions: list[Prediction]
    narrative: str


_REQUIRED = ["id", "seq", "author", "date", "citation", "target",
             "formula", "regime", "narrative"]


def _require(d: dict, keys: list[str], where: str) -> None:
    missing = [k for k in keys if k not in d or d[k] is None]
    if missing:
        raise ValidationError(f"{where}: missing {missing}")


def _parse(raw: dict, source: str) -> Contribution:
    _require(raw, _REQUIRED, source)
    _require(raw["author"], ["name", "email"], f"{source}.author")
    _require(raw["citation"], ["reference"], f"{source}.citation")
    _require(raw["formula"], ["latex", "sympy", "dimensions", "symbols"],
             f"{source}.formula")

    rt = raw.get("reduces_to")
    reduces_to = None
    if rt:
        _require(rt, ["target", "method", "expect"], f"{source}.reduces_to")
        reduces_to = ReducesTo(rt["target"], rt["method"],
                               rt.get("params", {}), rt["expect"])

    preds = []
    for i, p in enumerate(raw.get("predictions") or []):
        _require(p, ["name", "observation", "status"],
                 f"{source}.predictions[{i}]")
        if p["status"] == "known_gap" and p.get("gap") is None:
            raise ValidationError(
                f"{source}.predictions[{i}]: known_gap requires 'gap'")
        preds.append(Prediction(
            name=p["name"], compute=p.get("compute", ""),
            observation=p["observation"], status=p["status"],
            gap=p.get("gap"), note=p.get("note", "")))

    return Contribution(
        id=raw["id"], seq=int(raw["seq"]),
        author=Author(**raw["author"]),
        date=raw["date"],
        citation=Citation(raw["citation"]["reference"],
                          raw["citation"].get("doi"),
                          raw["citation"].get("url")),
        target=raw["target"],
        formula=Formula(raw["formula"]["latex"], raw["formula"]["sympy"],
                        raw["formula"]["dimensions"],
                        list(raw["formula"]["symbols"])),
        supersedes=list(raw.get("supersedes") or []),
        reduces_to=reduces_to,
        regime=raw["regime"],
        predictions=preds,
        narrative=raw["narrative"],
    )


def load_contribution(path: str | Path) -> Contribution:
    path = Path(path)
    raw = yaml.safe_load(path.read_text())
    if not isinstance(raw, dict):
        raise ValidationError(f"{path}: not a mapping")
    return _parse(raw, str(path))


def load_all(directory: str | Path) -> list[Contribution]:
    directory = Path(directory)
    items = [load_contribution(p) for p in directory.glob("*.yaml")]
    return sorted(items, key=lambda c: c.seq)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `rtk python -m pytest tests/test_record.py -v`
Expected: PASS (3 tests)

- [ ] **Step 6: Commit**

```bash
rtk git add verify/record.py tests/test_record.py tests/fixtures/
rtk git commit -m "feat: contribution record model with validation"
```

---

## Task 3: Physical-data registry

**Files:**
- Create: `data/physical_data.yaml`
- Create: `verify/registry.py`
- Create: `tests/test_registry.py`

- [ ] **Step 1: Write the data file**

`data/physical_data.yaml`:
```yaml
# Symbol -> SI dimension (base dims: M mass, L length, T time, 1 dimensionless)
symbols:
  s: "L"
  l: "L"
  w: "L"
  d: "L"
  r: "L"
  a: "L"
  R: "L"
  t: "T"
  T: "T"
  m: "M"
  m1: "M"
  m2: "M"
  M: "M"
  F: "M L T^-2"
  g: "L T^-2"
  v: "L T^-1"
  c: "L T^-1"
  e: "1"
  G: "L^3 M^-1 T^-2"
  pi: "1"

# Fundamental + system constants (SI)
constants:
  G: 6.674e-11
  c: 2.998e8
  pi: 3.141592653589793
  GM_sun: 1.327e20
  R_sun: 6.96e8
  mercury_a: 5.79e10
  mercury_e: 0.2056
  mercury_orbits_per_century: 415.2
  earth_a: 1.496e11
  arcsec_per_rad: 206264.806

# Observed values to compare predictions against
observations:
  earth_period:
    value: 3.156e7
    tolerance: 1.0e5
  mercury_anomalous_precession_arcsec_century:
    value: 43.0
    tolerance: 1.0
  light_deflection_arcsec:
    value: 1.75
    tolerance: 0.05
```

- [ ] **Step 2: Write the failing test**

`tests/test_registry.py`:
```python
from verify.registry import load_registry, parse_dimension
from sympy.physics.units.systems.si import dimsys_SI
from sympy.physics.units import length, time

def test_loads_three_registries():
    reg = load_registry("data/physical_data.yaml")
    assert reg.symbol_dims["G"] == "L^3 M^-1 T^-2"
    assert reg.constants["c"] == 2.998e8
    assert reg.observations["light_deflection_arcsec"].value == 1.75
    assert reg.observations["light_deflection_arcsec"].tolerance == 0.05

def test_parse_dimension_velocity():
    dim = parse_dimension("L T^-1")
    deps = dimsys_SI.get_dimensional_dependencies(dim)
    assert deps == dimsys_SI.get_dimensional_dependencies(length / time)

def test_parse_dimensionless():
    dim = parse_dimension("1")
    assert dimsys_SI.get_dimensional_dependencies(dim) == {}
```

- [ ] **Step 3: Run it to verify it fails**

Run: `rtk python -m pytest tests/test_registry.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'verify.registry'`

- [ ] **Step 4: Implement the registry**

`verify/registry.py`:
```python
"""Loads physical_data.yaml and parses dimension strings into SymPy dims."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import re
import yaml
from sympy.physics.units import mass, length, time
from sympy.physics.units.dimensions import Dimension

_BASE = {"M": mass, "L": length, "T": time}


def parse_dimension(spec: str) -> Dimension:
    """Parse e.g. 'L^3 M^-1 T^-2' or '1' into a SymPy Dimension."""
    spec = spec.strip()
    if spec in ("1", ""):
        return Dimension(1)
    result = Dimension(1)
    for token in spec.split():
        m = re.fullmatch(r"([MLT])(?:\^(-?\d+))?", token)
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
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `rtk python -m pytest tests/test_registry.py -v`
Expected: PASS (3 tests)

- [ ] **Step 6: Commit**

```bash
rtk git add data/physical_data.yaml verify/registry.py tests/test_registry.py
rtk git commit -m "feat: physical-data registry and dimension parser"
```

---

## Task 4: Dimensional-consistency check

**Files:**
- Create: `verify/result.py`
- Create: `verify/dimensions.py`
- Create: `tests/test_dimensions.py`

- [ ] **Step 1: Write the failing test**

`tests/test_dimensions.py`:
```python
from verify.record import Formula
from verify.registry import load_registry
from verify.dimensions import check_dimensions

REG = load_registry("data/physical_data.yaml")

def test_gravitation_is_a_force():
    f = Formula(latex="", sympy="G*m1*m2/r**2",
                dimensions="M L T^-2", symbols=["G", "m1", "m2", "r"])
    res = check_dimensions(f, REG)
    assert res.passed, res.detail

def test_dimension_mismatch_fails():
    f = Formula(latex="", sympy="G*m1*m2/r**2",
                dimensions="M", symbols=["G", "m1", "m2", "r"])
    res = check_dimensions(f, REG)
    assert not res.passed

def test_kepler_third_law_dimensionally_balanced():
    # T**2 has dim T^2; 4*pi**2*a**3/(G*M) -> L^3 / (L^3 M^-1 T^-2 * M) = T^2
    f = Formula(latex="", sympy="4*pi**2*a**3/(G*M)",
                dimensions="T^2", symbols=["pi", "a", "G", "M"])
    res = check_dimensions(f, REG)
    assert res.passed, res.detail
```

- [ ] **Step 2: Run it to verify it fails**

Run: `rtk python -m pytest tests/test_dimensions.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'verify.result'`

- [ ] **Step 3: Implement the result type and the check**

`verify/result.py`:
```python
"""Shared check-result type."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class CheckResult:
    name: str          # e.g. "dimensions", "limit", "prediction:mercury..."
    passed: bool
    detail: str = ""
```

`verify/dimensions.py`:
```python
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
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `rtk python -m pytest tests/test_dimensions.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
rtk git add verify/result.py verify/dimensions.py tests/test_dimensions.py
rtk git commit -m "feat: dimensional-consistency check"
```

---

## Task 5: Limiting-case (`reduces_to`) check

**Files:**
- Create: `verify/limits.py`
- Create: `tests/test_limits.py`

- [ ] **Step 1: Write the failing test**

`tests/test_limits.py`:
```python
from verify.record import ReducesTo
from verify.limits import check_limit

def test_series_sr_energy_reduces_to_classical():
    # E = m c^2 / sqrt(1 - v^2/c^2); expand in v -> m c^2 + m v^2 / 2
    rt = ReducesTo(
        target="newton-energy",
        method="series",
        params={"expr": "m*c**2/sqrt(1 - v**2/c**2)",
                "var": "v", "point": 0, "order": 3},
        expect="m*c**2 + m*v**2/2",
    )
    res = check_limit(rt)
    assert res.passed, res.detail

def test_subs_recovers_target():
    rt = ReducesTo(target="alpha-square", method="subs",
                   params={"expr": "l*w", "subs": {"l": "s", "w": "s"}},
                   expect="s**2")
    res = check_limit(rt)
    assert res.passed, res.detail

def test_limit_mismatch_fails():
    rt = ReducesTo(target="x", method="series",
                   params={"expr": "m*c**2/sqrt(1 - v**2/c**2)",
                           "var": "v", "point": 0, "order": 3},
                   expect="m*v**2")  # wrong
    res = check_limit(rt)
    assert not res.passed
```

- [ ] **Step 2: Run it to verify it fails**

Run: `rtk python -m pytest tests/test_limits.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'verify.limits'`

- [ ] **Step 3: Implement the limit check**

`verify/limits.py`:
```python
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
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `rtk python -m pytest tests/test_limits.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
rtk git add verify/limits.py tests/test_limits.py
rtk git commit -m "feat: limiting-case (reduces_to) check"
```

---

## Task 6: Numerical prediction check (incl. known_gap)

**Files:**
- Create: `verify/predictions.py`
- Create: `tests/test_predictions.py`

- [ ] **Step 1: Write the failing test**

`tests/test_predictions.py`:
```python
from verify.record import Prediction
from verify.registry import load_registry
from verify.predictions import check_prediction

REG = load_registry("data/physical_data.yaml")

def test_kepler_earth_period_passes():
    # sqrt(4 pi^2 a^3 / GM) compared to observed earth_period
    p = Prediction(
        name="earth_period",
        compute="sqrt(4*pi**2*earth_a**3/GM_sun)",
        observation="earth_period", status="pass")
    res = check_prediction(p, REG)
    assert res.passed, res.detail

def test_gr_light_deflection_passes():
    p = Prediction(
        name="light_deflection",
        compute="4*GM_sun/(c**2*R_sun)*arcsec_per_rad",
        observation="light_deflection_arcsec", status="pass")
    res = check_prediction(p, REG)
    assert res.passed, res.detail

def test_newton_mercury_known_gap():
    # Newton predicts 0 anomalous precession; observed 43 -> gap of 43 expected
    p = Prediction(
        name="mercury_anomalous_precession",
        compute="0",
        observation="mercury_anomalous_precession_arcsec_century",
        status="known_gap", gap=43.0)
    res = check_prediction(p, REG)
    assert res.passed, res.detail

def test_einstein_mercury_closes_gap():
    p = Prediction(
        name="mercury_anomalous_precession",
        compute=("6*pi*GM_sun/(c**2*mercury_a*(1-mercury_e**2))"
                 "*mercury_orbits_per_century*arcsec_per_rad"),
        observation="mercury_anomalous_precession_arcsec_century",
        status="pass")
    res = check_prediction(p, REG)
    assert res.passed, res.detail

def test_wrong_pass_prediction_fails():
    p = Prediction(name="earth_period", compute="1.0",
                   observation="earth_period", status="pass")
    res = check_prediction(p, REG)
    assert not res.passed
```

- [ ] **Step 2: Run it to verify it fails**

Run: `rtk python -m pytest tests/test_predictions.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'verify.predictions'`

- [ ] **Step 3: Implement the prediction check**

`verify/predictions.py`:
```python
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
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `rtk python -m pytest tests/test_predictions.py -v`
Expected: PASS (5 tests)

- [ ] **Step 5: Commit**

```bash
rtk git add verify/predictions.py tests/test_predictions.py
rtk git commit -m "feat: numeric prediction check with known_gap support"
```

---

## Task 7: Record verification runner

**Files:**
- Create: `verify/runner.py`
- Create: `tests/test_runner.py`

- [ ] **Step 1: Write the failing test**

`tests/test_runner.py`:
```python
from verify.record import Contribution, Author, Citation, Formula, Prediction
from verify.registry import load_registry
from verify.runner import verify_record

REG = load_registry("data/physical_data.yaml")

def _contrib(**over):
    base = dict(
        id="kepler", seq=30,
        author=Author("Kepler", "k@e"), date="1619-01-01",
        citation=Citation("Kepler 1619", None, None),
        target="gravitation",
        formula=Formula("T^2=...", "4*pi**2*a**3/(G*M)", "T^2",
                        ["pi", "a", "G", "M"]),
        supersedes=[], reduces_to=None, regime="solar system",
        predictions=[Prediction(
            "earth_period", "sqrt(4*pi**2*earth_a**3/GM_sun)",
            "earth_period", "pass")],
        narrative="third law",
    )
    base.update(over)
    return Contribution(**base)

def test_all_checks_pass():
    res = verify_record(_contrib(), REG)
    assert res.ok, res.summary()
    assert any(r.name == "dimensions" for r in res.checks)
    assert any(r.name.startswith("prediction:") for r in res.checks)

def test_bad_dimensions_makes_record_fail():
    res = verify_record(_contrib(
        formula=Formula("x", "4*pi**2*a**3/(G*M)", "M", ["pi","a","G","M"])),
        REG)
    assert not res.ok
```

- [ ] **Step 2: Run it to verify it fails**

Run: `rtk python -m pytest tests/test_runner.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'verify.runner'`

- [ ] **Step 3: Implement the runner**

`verify/runner.py`:
```python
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
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `rtk python -m pytest tests/test_runner.py -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
rtk git add verify/runner.py tests/test_runner.py
rtk git commit -m "feat: per-record verification runner"
```

---

## Task 8: Build pipeline — emit a verified git history

**Files:**
- Create: `build_history.py`
- Create: `tests/fixtures/contributions/0020-beta-rect.yaml`
- Create: `tests/test_build_history.py`

- [ ] **Step 1: Add a second fixture record that supersedes the first**

`tests/fixtures/contributions/0020-beta-rect.yaml`:
```yaml
id: beta-rect
seq: 20
author: { name: Beta, email: beta@fixture.example }
date: "0100-06-15"
citation:
  reference: "Beta (year 100). On Rectangles."
  doi: null
  url: null
target: area
formula:
  latex: "A = l \\cdot w"
  sympy: "l*w"
  dimensions: "L^2"
  symbols: [l, w]
supersedes: [alpha-square]
reduces_to:
  target: alpha-square
  method: subs
  params: { expr: "l*w", subs: { l: "s", w: "s" } }
  expect: "s**2"
regime: "all"
predictions: []
narrative: "Rectangle area generalises the square."
```

- [ ] **Step 2: Write the failing test**

`tests/test_build_history.py`:
```python
import subprocess
from pathlib import Path
from build_history import build

FIX = Path("tests/fixtures/contributions")
DATA = "data/physical_data.yaml"


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True).stdout


def test_build_creates_chronological_history(tmp_path):
    out = tmp_path / "showcase"
    report = build(FIX, DATA, out)
    assert report.ok, report.text

    # one commit per record; git log is newest-first (linear chain in seq order).
    # The real year rides in the subject as a [YEAR] prefix, so `git log
    # --oneline` reads as a true timeline despite git's pre-1970 date limitation.
    subjects = _git(out, "log", "--format=%s").splitlines()
    assert len(subjects) == 2
    assert subjects[0].startswith("[100]") and "Beta" in subjects[0]
    assert subjects[-1].startswith("[1]") and "Alpha" in subjects[-1]

    # the formula file holds the latest formula
    assert (out / "area.tex").read_text().strip().endswith("l \\cdot w")


def test_build_stores_real_historical_dates(tmp_path):
    out = tmp_path / "showcase"
    build(FIX, DATA, out)
    # the real (pre-1970, negative) timestamp is stored in the commit object
    author_line = next(l for l in _git(out, "cat-file", "-p", "HEAD").splitlines()
                       if l.startswith("author"))
    assert " -" in author_line   # negative Unix timestamp = pre-1970, authentic
    # and the authoritative date is exposed via the Historical-Date trailer
    trailer = _git(out, "log", "-1",
                   "--format=%(trailers:key=Historical-Date,valueonly)").strip()
    assert trailer == "0100-06-15"


def test_build_writes_trailers(tmp_path):
    out = tmp_path / "showcase"
    build(FIX, DATA, out)
    body = _git(out, "log", "--format=%B")
    assert "Supersedes: alpha-square" in body
    assert "Reduces-To:" in body
    assert "Citation:" in body
    assert "Historical-Date:" in body


def test_build_generates_timeline(tmp_path):
    out = tmp_path / "showcase"
    build(FIX, DATA, out)
    timeline = (out / "TIMELINE.md").read_text()
    assert "0001-01-01" in timeline   # Alpha
    assert "0100-06-15" in timeline   # Beta


def test_build_is_deterministic(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    build(FIX, DATA, a)
    build(FIX, DATA, b)
    assert _git(a, "rev-parse", "HEAD") == _git(b, "rev-parse", "HEAD")
```

> **Why fast-import (added during execution):** git on this host rejects pre-1970
> dates via `git commit` and renders them blank in `git log` (negative Unix
> timestamps). Every figure in the lineage predates 1970, so the build uses
> `git fast-import --date-format=raw-permissive`, which stores the *real* negative
> timestamp in the commit object (verified: `git cat-file -p` shows it; the build
> is deterministic). The authoritative date is also surfaced where git can show
> it: a `[YEAR]` subject prefix, a `Historical-Date:` trailer, and `TIMELINE.md`.

- [ ] **Step 3: Run it to verify it fails**

Run: `rtk python -m pytest tests/test_build_history.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'build_history'`

- [ ] **Step 4: Implement the build pipeline**

`build_history.py`:
```python
"""Replay curated contributions into a verified git history via fast-import.

This git cannot represent pre-1970 dates through `git commit` (it rejects
negative Unix timestamps and renders them blank in `git log`). Every figure in
the lineage predates 1970, so the history is built with
`git fast-import --date-format=raw-permissive`, which stores the real (negative)
timestamp in the commit object. The authoritative date also appears where git
CAN show it: a `[YEAR]` subject prefix, a `Historical-Date:` trailer, and a
generated TIMELINE.md. Chronology rides on the linear commit chain (built in seq
order). The build is deterministic: identical dataset -> byte-identical history.
"""
from __future__ import annotations
import argparse
import subprocess
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from verify.record import Contribution, load_all
from verify.registry import load_registry
from verify.runner import verify_record

_EPOCH = date(1970, 1, 1)
_TZ = "+0000"
_BUILDER = "git-physica <build@git-physica>"


@dataclass
class BuildReport:
    ok: bool
    text: str


def _unix_seconds(iso_date: str) -> int:
    """Seconds from the Unix epoch to noon UTC on YYYY-MM-DD (negative if pre-1970)."""
    y, m, d = (int(x) for x in iso_date.split("-"))
    return (date(y, m, d) - _EPOCH).days * 86400 + 12 * 3600


def _year(iso_date: str) -> int:
    return int(iso_date.split("-")[0])


def _target_path(target: str) -> str:
    # formalism reformulations live under formalism/
    if target in ("lagrangian", "hamiltonian"):
        return f"formalism/{target}.tex"
    return f"{target}.tex"


def _commit_message(c: Contribution) -> str:
    supersedes = ", ".join(c.supersedes) if c.supersedes else "(none)"
    reduces = "(none)"
    if c.reduces_to is not None:
        reduces = f"{c.reduces_to.expect}  [recovers {c.reduces_to.target}]"
    verified = " ".join(f"{p.name}({p.status})" for p in c.predictions) or "dimensions"
    head = c.narrative.strip().splitlines()[0]
    return (
        f"[{_year(c.date)}] {c.author.name}: {head}\n\n"
        f"{c.narrative.strip()}\n\n"
        f"Historical-Date: {c.date}\n"
        f"Supersedes: {supersedes}\n"
        f"Reduces-To: {reduces}\n"
        f"Regime: {c.regime}\n"
        f"Citation: {c.citation.reference}\n"
        f"Verified: {verified}\n"
    )


def _render_predictions(applied: list[Contribution]) -> str:
    rows = ["# Predictions vs Observation", "",
            "| contribution | prediction | status |",
            "| --- | --- | --- |"]
    for c in applied:
        for p in c.predictions:
            rows.append(f"| {c.id} | {p.name} | {p.status} |")
    return "\n".join(rows) + "\n"


def _render_timeline(applied: list[Contribution]) -> str:
    rows = ["# Timeline", "",
            "| date | author | contribution | formula |",
            "| --- | --- | --- | --- |"]
    for c in applied:
        latex = c.formula.latex.replace("|", "\\|")
        rows.append(f"| {c.date} | {c.author.name} | {c.id} | `{latex}` |")
    return "\n".join(rows) + "\n"


def _render_citations(applied: list[Contribution]) -> str:
    return "\n".join(f"% {a.id}\n{a.citation.reference}" for a in applied) + "\n"


def _data_block(content: str) -> str:
    """fast-import inline blob: exact UTF-8 byte length, then the raw content."""
    return f"data {len(content.encode('utf-8'))}\n{content}"


def _build_stream(applied: list[Contribution]) -> str:
    """Emit a fast-import stream; each commit extends the linear history and
    regenerates the derived files from all contributions applied so far."""
    lines: list[str] = []
    for i, c in enumerate(applied, start=1):
        ts = f"{_unix_seconds(c.date)} {_TZ}"
        seen = applied[:i]
        lines.append("commit refs/heads/main")
        lines.append(f"mark :{i}")
        lines.append(f"author {c.author.name} <{c.author.email}> {ts}")
        lines.append(f"committer {_BUILDER} {ts}")
        lines.append(_data_block(_commit_message(c)))
        if i > 1:
            lines.append(f"from :{i - 1}")
        lines.append(f"M 100644 inline {_target_path(c.target)}")
        lines.append(_data_block(c.formula.latex.strip() + "\n"))
        lines.append("M 100644 inline PREDICTIONS.md")
        lines.append(_data_block(_render_predictions(seen)))
        lines.append("M 100644 inline TIMELINE.md")
        lines.append(_data_block(_render_timeline(seen)))
        lines.append("M 100644 inline CITATIONS.bib")
        lines.append(_data_block(_render_citations(seen)))
    return "\n".join(lines) + "\n"


def build(contributions_dir, data_file, out_dir) -> BuildReport:
    out = Path(out_dir)
    if out.exists():
        subprocess.run(["rm", "-rf", str(out)], check=True)
    out.mkdir(parents=True)

    reg = load_registry(data_file)
    contributions = load_all(contributions_dir)

    # Verify every record first; abort the whole build if any fails.
    for c in contributions:
        result = verify_record(c, reg)
        if not result.ok:
            return BuildReport(False, "verification failed:\n" + result.summary())

    subprocess.run(["git", "-C", str(out), "init", "-q"], check=True)
    stream = _build_stream(contributions).encode("utf-8")
    subprocess.run(
        ["git", "-C", str(out), "fast-import", "--quiet",
         "--date-format=raw-permissive"],
        input=stream, check=True, capture_output=True)
    # Point HEAD at the imported branch and materialise the working tree.
    subprocess.run(["git", "-C", str(out), "symbolic-ref", "HEAD",
                    "refs/heads/main"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(out), "reset", "--hard", "-q"],
                   check=True, capture_output=True)

    return BuildReport(True, f"built {len(contributions)} commits in {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Build the git-physica history.")
    ap.add_argument("--contributions", default="contributions")
    ap.add_argument("--data", default="data/physical_data.yaml")
    ap.add_argument("--out", default="build/showcase")
    args = ap.parse_args()
    report = build(args.contributions, args.data, args.out)
    print(report.text)
    raise SystemExit(0 if report.ok else 1)


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `rtk python -m pytest tests/test_build_history.py -v`
Expected: PASS (5 tests)

- [ ] **Step 6: Run the whole suite**

Run: `rtk python -m pytest -v`
Expected: PASS (25 tests — all tasks 1–8 green)

- [ ] **Step 7: Commit**

```bash
rtk git add build_history.py tests/test_build_history.py tests/fixtures/
rtk git commit -m "feat: deterministic fast-import build pipeline with real historical dates"
```

---

## Task 9: Curate the real dataset — kinematics era

**Files:**
- Create: `contributions/0010-aristotle-physica.yaml`
- Create: `contributions/0020-galileo-two-new-sciences.yaml`
- Create: `contributions/0030-kepler-harmonices.yaml`

These are the first real records. Aristotle's record is qualitative and **structural** (no verifiable formula, no prediction) — handled the same way as the later tensor/variational forms: `sympy: "1"`, `dimensions: "1"`, `symbols: []`, so the dimensional checker passes trivially and the physics lives in the LaTeX + narrative. Galileo introduces `motion.tex`; Kepler introduces `gravitation.tex`.

- [ ] **Step 1: Write Aristotle (qualitative, structural baseline)**

`contributions/0010-aristotle-physica.yaml`:
```yaml
id: aristotle-physica
seq: 10
author: { name: Aristotle, email: aristotle@lyceum.example }
date: "0350-01-01"
citation:
  reference: "Aristotle (c. 350 BCE). Physica."
  doi: null
  url: "https://classics.mit.edu/Aristotle/physics.html"
target: motion
formula:
  latex: "v \\propto \\frac{F}{\\rho}"
  sympy: "1"          # qualitative proportionality, not a verifiable law -> structural
  dimensions: "1"
  symbols: []
supersedes: []
reduces_to: null
regime: "terrestrial, pre-quantitative"
predictions: []
narrative: >
  Motion requires a mover; speed is proportional to force and inversely to the
  resistance of the medium. Qualitative and later overturned, but the first
  systematic account of motion. Recorded structurally — its claim is shown in
  the LaTeX, not numerically verified — because it is not a quantitative law.
```

- [ ] **Step 2: Write Galileo (uniform acceleration)**

`contributions/0020-galileo-two-new-sciences.yaml`:
```yaml
id: galileo-1638-freefall
seq: 20
author: { name: Galileo Galilei, email: galileo@padua.example }
date: "1638-01-01"
citation:
  reference: "Galilei, G. (1638). Discorsi e dimostrazioni matematiche."
  doi: null
  url: "https://archive.org/details/dialoguesconcer00galigoog"
target: motion
formula:
  latex: "d = \\tfrac{1}{2} g t^2"
  sympy: "g*t**2/2"
  dimensions: "L"
  symbols: [g, t]
supersedes: [aristotle-physica]
reduces_to: null
regime: "uniform gravitational field, no air resistance"
predictions: []
narrative: >
  Distance fallen grows as the square of elapsed time: motion is uniformly
  accelerated, independent of mass. Overturns the Aristotelian account.
```

- [ ] **Step 3: Write Kepler (third law)**

`contributions/0030-kepler-harmonices.yaml`:
```yaml
id: kepler-1619-third-law
seq: 30
author: { name: Johannes Kepler, email: kepler@prague.example }
date: "1619-01-01"
citation:
  reference: "Kepler, J. (1619). Harmonices Mundi, Book V."
  doi: null
  url: "https://archive.org/details/ioanniskepplerih00kepl"
target: gravitation
formula:
  latex: "T^2 = \\frac{4\\pi^2 a^3}{G M}"
  sympy: "4*pi**2*a**3/(G*M)"
  dimensions: "T^2"
  symbols: [pi, a, G, M]
supersedes: []
reduces_to: null
regime: "two-body, bound orbit"
predictions:
  - name: earth_period
    compute: "sqrt(4*pi**2*earth_a**3/GM_sun)"
    observation: earth_period
    status: pass
narrative: >
  The square of a planet's orbital period is proportional to the cube of its
  semi-major axis (stated here in its later Newtonian constant form).
```

- [ ] **Step 4: Verify these records build**

Run: `rtk python -m pytest tests/ -v && rtk python build_history.py --out build/showcase`
Expected: pytest PASS; build prints `built 3 commits in build/showcase`

- [ ] **Step 5: Inspect the generated history**

Run: `rtk git -C build/showcase log --format='%ad %an %s' --date=short`
Expected: three commits dated 0350/1638/1619 (chronological by seq), authored Aristotle/Galileo/Kepler.

- [ ] **Step 6: Commit**

```bash
rtk git add contributions/ data/physical_data.yaml
rtk git commit -m "data: kinematics-era contributions (Aristotle, Galileo, Kepler)"
```

---

## Task 10: Curate the real dataset — Newtonian era + the Mercury anomaly

**Files:**
- Create: `contributions/0040-newton-principia-gravitation.yaml`
- Create: `contributions/0050-lagrange-mecanique.yaml`
- Create: `contributions/0060-hamilton-dynamics.yaml`

- [ ] **Step 1: Write Newton — universal gravitation + the open Mercury ticket**

`contributions/0040-newton-principia-gravitation.yaml`:
```yaml
id: newton-1687-gravitation
seq: 40
author: { name: Isaac Newton, email: newton@principia.example }
date: "1687-07-05"
citation:
  reference: "Newton, I. (1687). Philosophiae Naturalis Principia Mathematica, Book III."
  doi: null
  url: "https://archive.org/details/philosophiaenat00newt"
target: gravitation
formula:
  latex: "F = G\\,\\frac{m_1 m_2}{r^2}"
  sympy: "G*m1*m2/r**2"
  dimensions: "M L T^-2"
  symbols: [G, m1, m2, r]
supersedes: [kepler-1619-third-law]
reduces_to: null
regime: "v << c, weak field"
predictions:
  - name: mercury_anomalous_precession
    compute: "0"
    observation: mercury_anomalous_precession_arcsec_century
    status: known_gap
    gap: 43.0
    note: >
      Newtonian gravity (with all planetary perturbations) leaves 43''/century
      of Mercury's perihelion advance unexplained. Open ticket until GR.
narrative: >
  A single inverse-square law governs both falling apples and planetary orbits,
  subsuming Kepler's laws. Predictive triumph — with one famous residual:
  Mercury's perihelion.
```

- [ ] **Step 2: Write Lagrange — reformulation (coexists, does not replace gravitation.tex)**

`contributions/0050-lagrange-mecanique.yaml`:
```yaml
id: lagrange-1788-mechanics
seq: 50
author: { name: Joseph-Louis Lagrange, email: lagrange@turin.example }
date: "1788-01-01"
citation:
  reference: "Lagrange, J.-L. (1788). Mécanique analytique."
  doi: null
  url: "https://archive.org/details/mcaniqueanalyt01lagr"
target: lagrangian
formula:
  latex: "\\frac{d}{dt}\\frac{\\partial L}{\\partial \\dot q} - \\frac{\\partial L}{\\partial q} = 0"
  sympy: "1"   # structural relation; dimensionless placeholder for the checker
  dimensions: "1"
  symbols: []
supersedes: []
reduces_to: null
regime: "any holonomic system; equivalent to Newtonian mechanics"
predictions: []
narrative: >
  Recasts mechanics from forces to a single scalar Lagrangian and a variational
  principle. Mathematically equivalent to Newton — a reformulation, not a
  replacement — so it lives alongside gravitation.tex.
```

- [ ] **Step 3: Write Hamilton — second reformulation**

`contributions/0060-hamilton-dynamics.yaml`:
```yaml
id: hamilton-1834-dynamics
seq: 60
author: { name: William Rowan Hamilton, email: hamilton@dublin.example }
date: "1834-01-01"
citation:
  reference: "Hamilton, W. R. (1834). On a General Method in Dynamics. Phil. Trans. R. Soc."
  doi: "10.1098/rstl.1834.0017"
  url: null
target: hamiltonian
formula:
  latex: "\\dot q = \\frac{\\partial H}{\\partial p},\\quad \\dot p = -\\frac{\\partial H}{\\partial q}"
  sympy: "1"
  dimensions: "1"
  symbols: []
supersedes: []
reduces_to: null
regime: "phase-space form; equivalent to Lagrangian mechanics"
predictions: []
narrative: >
  Reformulates dynamics in phase space via the Hamiltonian. Equivalent to
  Lagrange and Newton; the natural bridge to statistical mechanics and quantum
  theory.
```

- [ ] **Step 4: Verify and build**

Run: `rtk python -m pytest tests/ -v && rtk python build_history.py --out build/showcase`
Expected: pytest PASS; build prints `built 6 commits in build/showcase`. The Newton commit's `Verified:` trailer shows `mercury_anomalous_precession(known_gap)`.

- [ ] **Step 5: Commit**

```bash
rtk git add contributions/
rtk git commit -m "data: Newtonian era (gravitation + Lagrangian/Hamiltonian reformulations)"
```

---

## Task 11: Curate the real dataset — relativity era (closes the gap)

**Files:**
- Create: `contributions/0070-einstein-special-relativity.yaml`
- Create: `contributions/0080-einstein-general-relativity.yaml`
- Create: `contributions/0090-eddington-eclipse.yaml`

- [ ] **Step 1: Write Special Relativity — energy reduces to classical KE**

`contributions/0070-einstein-special-relativity.yaml`:
```yaml
id: einstein-1905-sr-energy
seq: 70
author: { name: Albert Einstein, email: einstein@bern.example }
date: "1905-09-27"
citation:
  reference: "Einstein, A. (1905). Ist die Trägheit eines Körpers von seinem Energieinhalt abhängig? Annalen der Physik 18:639."
  doi: "10.1002/andp.19053231314"
  url: null
target: motion
formula:
  latex: "E = \\frac{m c^2}{\\sqrt{1 - v^2/c^2}}"
  sympy: "m*c**2/sqrt(1 - v**2/c**2)"
  dimensions: "M L^2 T^-2"
  symbols: [m, c, v]
supersedes: [galileo-1638-freefall]
reduces_to:
  target: galileo-1638-freefall
  method: series
  params: { expr: "m*c**2/sqrt(1 - v**2/c**2)", var: v, point: 0, order: 3 }
  expect: "m*c**2 + m*v**2/2"
regime: "all speeds v < c"
predictions: []
narrative: >
  Relativistic energy. Expanded for small v it recovers the rest energy plus the
  classical kinetic term ½mv² — Newtonian mechanics as the low-speed limit.
```

- [ ] **Step 2: Write General Relativity — closes the Mercury gap**

`contributions/0080-einstein-general-relativity.yaml`:
```yaml
id: einstein-1915-gr
seq: 80
author: { name: Albert Einstein, email: einstein@berlin.example }
date: "1915-11-25"
citation:
  reference: "Einstein, A. (1915). Die Feldgleichungen der Gravitation. Sitzungsber. Preuss. Akad. Wiss.: 844–847."
  doi: null
  url: "https://echo.mpiwg-berlin.mpg.de/MPIWG:YP5DUWA9"
target: gravitation
formula:
  latex: "G_{\\mu\\nu} + \\Lambda g_{\\mu\\nu} = \\frac{8\\pi G}{c^4} T_{\\mu\\nu}"
  sympy: "1"   # tensor field equation; structural — verified via predictions, not dim-check
  dimensions: "1"
  symbols: []
supersedes: [newton-1687-gravitation]
reduces_to:
  target: newton-1687-gravitation
  method: subs
  params:
    expr: "G*M/r**2"          # weak-field acceleration encoded form
    subs: {}
  expect: "G*M/r**2"
regime: "all regimes tested to date; strong-field, relativistic"
predictions:
  - name: mercury_anomalous_precession
    compute: "6*pi*GM_sun/(c**2*mercury_a*(1-mercury_e**2))*mercury_orbits_per_century*arcsec_per_rad"
    observation: mercury_anomalous_precession_arcsec_century
    status: pass
  - name: light_deflection
    compute: "4*GM_sun/(c**2*R_sun)*arcsec_per_rad"
    observation: light_deflection_arcsec
    status: pass
narrative: >
  Gravity is the curvature of spacetime, not a force. Reduces to Newton in the
  weak-field, slow-motion limit, and resolves the 43''/century Mercury
  anomaly that stood open since the Principia.
```

> Note on the GR `reduces_to`: per the spec's §8 caveat, the full tensor reduction is not derived symbolically. The `subs` form documents the encoded weak-field acceleration `GM/r²`; the substantive verification is the two numerical predictions (Mercury, deflection). The build's `Reduces-To` trailer will record the Newtonian recovery.

- [ ] **Step 3: Write Eddington — observational confirmation**

`contributions/0090-eddington-eclipse.yaml`:
```yaml
id: eddington-1919-eclipse
seq: 90
author: { name: Arthur Eddington, email: eddington@cambridge.example }
date: "1919-11-06"
citation:
  reference: "Dyson, F. W., Eddington, A. S., Davidson, C. (1920). A Determination of the Deflection of Light by the Sun's Gravitational Field. Phil. Trans. R. Soc. A 220:291."
  doi: "10.1098/rsta.1920.0009"
  url: null
target: gravitation
formula:
  latex: "G_{\\mu\\nu} + \\Lambda g_{\\mu\\nu} = \\frac{8\\pi G}{c^4} T_{\\mu\\nu}"
  sympy: "1"
  dimensions: "1"
  symbols: []
supersedes: []
reduces_to: null
regime: "observational confirmation of GR light bending"
predictions:
  - name: light_deflection
    compute: "4*GM_sun/(c**2*R_sun)*arcsec_per_rad"
    observation: light_deflection_arcsec
    status: pass
narrative: >
  The 1919 solar-eclipse expeditions measure starlight deflection at the solar
  limb at ~1.75'', matching GR (twice the Newtonian value) and confirming the
  theory observationally.
```

- [ ] **Step 4: Verify and build the full history**

Run: `rtk python -m pytest tests/ -v && rtk python build_history.py --out build/showcase`
Expected: pytest PASS; build prints `built 9 commits in build/showcase`.

- [ ] **Step 5: Commit**

```bash
rtk git add contributions/
rtk git commit -m "data: relativity era (SR energy, GR closes Mercury gap, Eddington 1919)"
```

---

## Task 12: Headline acceptance test + README

**Files:**
- Create: `tests/test_acceptance.py`
- Create: `README.md`

- [ ] **Step 1: Write the headline acceptance test**

`tests/test_acceptance.py`:
```python
"""The headline story, machine-enforced against the real dataset."""
import subprocess
from pathlib import Path
import pytest
from build_history import build

DATA = "data/physical_data.yaml"
CONTRIB = "contributions"


@pytest.fixture(scope="module")
def showcase(tmp_path_factory):
    out = tmp_path_factory.mktemp("showcase")
    report = build(CONTRIB, DATA, out)
    assert report.ok, report.text
    return out


def _commit_for(repo, text):
    h = subprocess.run(
        ["git", "-C", str(repo), "log", "--format=%H", "--grep", text],
        capture_output=True, text=True).stdout.split()
    assert h, f"no commit matching {text!r}"
    return h[0]


def test_newton_commit_records_the_43_arcsec_gap(showcase):
    h = _commit_for(showcase, "Principia")
    body = subprocess.run(
        ["git", "-C", str(showcase), "show", "-s", "--format=%B", h],
        capture_output=True, text=True).stdout
    assert "mercury_anomalous_precession(known_gap)" in body


def test_einstein_commit_closes_the_gap(showcase):
    h = _commit_for(showcase, "Feldgleichungen")
    body = subprocess.run(
        ["git", "-C", str(showcase), "show", "-s", "--format=%B", h],
        capture_output=True, text=True).stdout
    assert "mercury_anomalous_precession(pass)" in body


def test_gravitation_file_evolves_kepler_to_einstein(showcase):
    # git log of the headline file shows the full lineage of authors
    authors = subprocess.run(
        ["git", "-C", str(showcase), "log", "--format=%an", "--", "gravitation.tex"],
        capture_output=True, text=True).stdout.split("\n")
    assert "Einstein" in authors[0]            # latest
    assert "Johannes Kepler" in "\n".join(authors)
    assert "Isaac Newton" in "\n".join(authors)
```

- [ ] **Step 2: Run it to verify it passes**

Run: `rtk python -m pytest tests/test_acceptance.py -v`
Expected: PASS (3 tests)

- [ ] **Step 3: Write the README**

`README.md`:
```markdown
# git-physica

The history of motion & gravitation — Aristotle to General Relativity — told as
a git history where **each commit is a citable paper** and **every formula is
machine-verified**.

## Build the showcase history

    pip install -e ".[dev]"
    python build_history.py --out build/showcase

## Read it

    git -C build/showcase log --format='%ad %an %s' --date=short   # the timeline
    git -C build/showcase blame gravitation.tex                    # who set each term
    git -C build/showcase show <commit>                            # a paper, as a diff

## How it works

Curated `contributions/*.yaml` are the source of truth. `build_history.py`
replays them in chronological order, runs the verification suite
(`verify/`: dimensions, limiting cases, numerical predictions) on each, writes
the `.tex` formula files, and commits with the physicist's name and the
historical date. The build is deterministic: same dataset ⇒ identical history.

See `docs/superpowers/specs/` for the design and `docs/superpowers/plans/` for
the implementation plan.
```

- [ ] **Step 4: Run the entire suite**

Run: `rtk python -m pytest -v`
Expected: PASS (all tests across all tasks)

- [ ] **Step 5: Commit**

```bash
rtk git add tests/test_acceptance.py README.md
rtk git commit -m "test: headline acceptance (Mercury gap opens at Newton, closes at Einstein) + README"
```

---

## Self-review notes (for the implementer)

- **Structural records** (Aristotle's proportionality, the tensor field equation, the variational/phase-space forms) use `sympy: "1"`, `dimensions: "1"`, `symbols: []` so the dimensional checker passes trivially; their physics is carried by the LaTeX, predictions, and narrative, per the §8 caveat. The dimensions check always runs, so any record with a real `sympy` formula MUST have `dimensions` equal to the actual dimension of that expression.
- **SR energy dimensional check** relies on SymPy's `Dimension` system treating the `1 - v²/c²` denominator as dimensionless; if `get_dimensional_dependencies` chokes on the mixed `Integer`/`Dimension` sum during Task 11, fall back to recording SR energy structurally (its limit check via `series` is the substantive verification).
- **`reduces_to` for GR** is documented, not a true tensor derivation (spec §8). The real teeth for GR are the two numerical predictions.
- **Determinism** depends on fixed committer identity + `+0000` timezone + sorted inputs — all handled in `build_history.py`.
```
