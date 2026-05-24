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
    branch: str = "main"
    parents: tuple = ()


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
        branch=raw.get("branch", "main"),
        parents=tuple(raw.get("parents") or []),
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
