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


_AVG_YEAR = 31556952  # seconds in a mean Gregorian year (pre-CE ordering)


def _is_bce(s: str) -> bool:
    return s.strip().endswith("BCE")


def _unix_seconds(iso_date: str) -> int:
    """Seconds from the Unix epoch (negative if pre-1970). Accepts 'YYYY-MM-DD'
    or '<N> BCE'."""
    s = iso_date.strip()
    if _is_bce(s):
        # BCE year N sits N+1970 mean-years before the 1970 epoch, so it sorts
        # strictly before every CE date (which are at most ~1970 years before).
        return -(int(s[:-3].strip()) + 1970) * _AVG_YEAR
    y, m, d = (int(x) for x in s.split("-"))
    return (date(y, m, d) - _EPOCH).days * 86400 + 12 * 3600


def _year(iso_date: str) -> str:
    """Display year for the [YEAR] subject prefix: '1687' or '350 BCE'."""
    s = iso_date.strip()
    return s if _is_bce(s) else str(int(s.split("-")[0]))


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
    """Emit a fast-import stream supporting branches and merge commits.

    Each record commits to refs/heads/<branch>. Parents come from the record's
    explicit `parents` (first = primary `from`, rest = `merge`), or — when none
    are given — from the current tip of the record's branch (linear). The very
    first record on a branch with no parents is a root. Derived files are a
    global rollup of every record with seq <= the current one, always written in
    full so merge commits never conflict."""
    lines: list[str] = []
    tip: dict[str, int] = {}        # branch -> latest mark on that branch
    id_to_mark: dict[str, int] = {}  # contribution id -> its mark
    for i, c in enumerate(applied, start=1):
        ts = f"{_unix_seconds(c.date)} {_TZ}"
        seen = applied[:i]
        if c.parents:
            parent_marks = []
            for pid in c.parents:
                if pid not in id_to_mark:
                    raise ValueError(
                        f"{c.id}: parent {pid!r} must appear earlier (lower seq)")
                parent_marks.append(id_to_mark[pid])
        elif c.branch in tip:
            parent_marks = [tip[c.branch]]
        else:
            parent_marks = []  # root of this branch
        lines.append(f"commit refs/heads/{c.branch}")
        lines.append(f"mark :{i}")
        lines.append(f"author {c.author.name} <{c.author.email}> {ts}")
        lines.append(f"committer {_BUILDER} {ts}")
        lines.append(_data_block(_commit_message(c)))
        if parent_marks:
            lines.append(f"from :{parent_marks[0]}")
            for pm in parent_marks[1:]:
                lines.append(f"merge :{pm}")
        lines.append(f"M 100644 inline {_target_path(c.target)}")
        lines.append(_data_block(c.formula.latex.strip() + "\n"))
        lines.append("M 100644 inline PREDICTIONS.md")
        lines.append(_data_block(_render_predictions(seen)))
        lines.append("M 100644 inline TIMELINE.md")
        lines.append(_data_block(_render_timeline(seen)))
        lines.append("M 100644 inline CITATIONS.bib")
        lines.append(_data_block(_render_citations(seen)))
        tip[c.branch] = i
        id_to_mark[c.id] = i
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
