"""The headline story + the unification DAG, machine-enforced against the real dataset."""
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


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True).stdout


def _grep_commit(repo, pattern):
    h = _git(repo, "log", "--all", "--format=%H", "--grep", pattern).split()
    assert h, f"no commit matching {pattern!r}"
    return h[0]


def _body(repo, h):
    return subprocess.run(["git", "-C", str(repo), "show", "-s", "--format=%B", h],
                          capture_output=True, text=True).stdout


def _nparents(repo, ref):
    return len(_git(repo, "rev-list", "--parents", "-n", "1", ref).split()) - 1


def _is_ancestor(repo, a, b):
    return subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", a, b]).returncode == 0


def _year_key(prefix):  # "[350 BCE]" or "[1687]"
    s = prefix.strip("[]").strip()
    return -int(s[:-3].strip()) if s.endswith("BCE") else int(s)


def test_newton_commit_records_the_43_arcsec_gap(showcase):
    h = _grep_commit(showcase, "Philosophiae Naturalis")
    assert "mercury_anomalous_precession(known_gap)" in _body(showcase, h)


def test_einstein_commit_closes_the_gap(showcase):
    h = _grep_commit(showcase, "Feldgleichungen")
    assert "mercury_anomalous_precession(pass)" in _body(showcase, h)


def test_gravitation_file_evolves_kepler_to_einstein(showcase):
    authors = _git(showcase, "log", "--format=%an", "--", "gravitation.tex").strip().split("\n")
    assert "Einstein" in authors[0]
    joined = "\n".join(authors)
    assert "Johannes Kepler" in joined and "Isaac Newton" in joined


def test_maxwell_is_a_merge_that_predicts_c(showcase):
    assert _nparents(showcase, "refs/heads/em") == 2          # E + M unified
    h = _grep_commit(showcase, "Dynamical Theory")
    assert "speed_of_light(pass)" in _body(showcase, h)


def test_special_relativity_is_a_merge(showcase):
    h = _grep_commit(showcase, "Tragheit")                    # SR citation
    assert len(_git(showcase, "rev-list", "--parents", "-n", "1", h).split()) - 1 == 2


def test_bohr_predicts_hydrogen_ground_state(showcase):
    h = _grep_commit(showcase, "Constitution of Atoms")
    assert "hydrogen_ground_state(pass)" in _body(showcase, h)


def test_gravity_and_standard_model_are_unmerged(showcase):
    gravity = _git(showcase, "rev-parse", "refs/heads/main").strip()      # GR / Eddington line
    sm = _git(showcase, "rev-parse", "refs/heads/qft").strip()            # Standard Model line
    assert not _is_ancestor(showcase, gravity, sm)
    assert not _is_ancestor(showcase, sm, gravity)   # quantum gravity: the open merge


def test_aristotle_is_bce_and_timeline_is_chronological(showcase):
    subjects = _git(showcase, "log", "--reverse", "--format=%s")          # HEAD = main ancestry
    prefixes = re.findall(r"^(\[[^\]]+\])", subjects, re.M)
    assert prefixes[0] == "[350 BCE]"
    keys = [_year_key(p) for p in prefixes]
    assert keys == sorted(keys), keys
