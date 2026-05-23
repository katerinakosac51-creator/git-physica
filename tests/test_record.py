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
