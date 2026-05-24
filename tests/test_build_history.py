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

    subjects = _git(out, "log", "--format=%s").splitlines()
    assert len(subjects) == 2
    assert subjects[0].startswith("[100]") and "Beta" in subjects[0]
    assert subjects[-1].startswith("[1]") and "Alpha" in subjects[-1]

    assert (out / "area.tex").read_text().strip().endswith("l \\cdot w")


def test_build_stores_real_historical_dates(tmp_path):
    out = tmp_path / "showcase"
    build(FIX, DATA, out)
    author_line = next(l for l in _git(out, "cat-file", "-p", "HEAD").splitlines()
                       if l.startswith("author"))
    assert " -" in author_line   # negative Unix timestamp = pre-1970, authentic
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
    assert "0001-01-01" in timeline
    assert "0100-06-15" in timeline


def test_build_is_deterministic(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    build(FIX, DATA, a)
    build(FIX, DATA, b)
    assert _git(a, "rev-parse", "HEAD") == _git(b, "rev-parse", "HEAD")
