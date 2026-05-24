"""The headline story, machine-enforced against the real dataset."""
import re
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


def _grep_commit(repo, pattern):
    h = subprocess.run(
        ["git", "-C", str(repo), "log", "--format=%H", "--grep", pattern],
        capture_output=True, text=True).stdout.split()
    assert h, f"no commit matching {pattern!r}"
    return h[0]


def _body(repo, h):
    return subprocess.run(
        ["git", "-C", str(repo), "show", "-s", "--format=%B", h],
        capture_output=True, text=True).stdout


def test_newton_commit_records_the_43_arcsec_gap(showcase):
    # "Philosophiae Naturalis" is unique to Newton's citation
    h = _grep_commit(showcase, "Philosophiae Naturalis")
    assert "mercury_anomalous_precession(known_gap)" in _body(showcase, h)


def test_einstein_commit_closes_the_gap(showcase):
    # "Feldgleichungen" is unique to the GR citation
    h = _grep_commit(showcase, "Feldgleichungen")
    assert "mercury_anomalous_precession(pass)" in _body(showcase, h)


def test_gravitation_file_evolves_kepler_to_einstein(showcase):
    authors = subprocess.run(
        ["git", "-C", str(showcase), "log", "--format=%an", "--", "gravitation.tex"],
        capture_output=True, text=True).stdout.strip().split("\n")
    assert "Einstein" in authors[0]            # latest author of gravitation.tex
    joined = "\n".join(authors)
    assert "Johannes Kepler" in joined
    assert "Isaac Newton" in joined


def test_timeline_is_strictly_chronological(showcase):
    subjects = subprocess.run(
        ["git", "-C", str(showcase), "log", "--reverse", "--format=%s"],
        capture_output=True, text=True).stdout
    years = [int(m) for m in re.findall(r"^\[(\d+)\]", subjects, re.M)]
    assert len(years) == 9
    assert years == sorted(years), years
