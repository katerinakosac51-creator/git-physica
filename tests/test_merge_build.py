import subprocess
from pathlib import Path
from build_history import build

MERGE_FIX = Path("tests/fixtures/merge_contributions")
DATA = "data/physical_data.yaml"


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True).stdout


def test_all_four_commits_exist(tmp_path):
    out = tmp_path / "s"
    report = build(MERGE_FIX, DATA, out)
    assert report.ok, report.text
    assert _git(out, "rev-list", "--all", "--count").strip() == "4"


def test_merge_commit_has_two_parents(tmp_path):
    out = tmp_path / "s"
    build(MERGE_FIX, DATA, out)
    # the seq-40 'merge' record is the tip of refs/heads/main
    fields = _git(out, "rev-list", "--parents", "-n", "1", "refs/heads/main").split()
    assert len(fields) == 3, fields  # self + 2 parents

def test_branches_exist(tmp_path):
    out = tmp_path / "s"
    build(MERGE_FIX, DATA, out)
    branches = _git(out, "branch", "--list", "--format=%(refname:short)").split()
    assert set(branches) >= {"main", "left", "right"}


def test_merge_build_is_deterministic(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    build(MERGE_FIX, DATA, a)
    build(MERGE_FIX, DATA, b)
    assert _git(a, "rev-parse", "refs/heads/main") == _git(b, "rev-parse", "refs/heads/main")
