"""Static integrity checks for the git-physica dataset (no git, no build needed).

Validates the whole contributions/ set so the dataset can't silently rot as it
grows:
  * unique ids and unique seqs
  * every `parents` and `supersedes` id resolves, and parents precede their child
    in `seq` (the topological/chronological order)
  * no cycles in the parent graph
  * every record on a non-root branch actually has a parent (no orphan roots)
  * every formula symbol is known to the registry
  * every prediction observation is known to the registry
  * every record passes the verification suite (dimensions / limits / predictions)

Exits non-zero on any problem, so it can gate CI.

Usage:  python lint.py
"""
from __future__ import annotations
import argparse
import sys

from verify.record import load_all
from verify.registry import load_registry
from verify.runner import verify_record


def lint(contributions_dir: str = "contributions",
         data_file: str = "data/physical_data.yaml") -> list[str]:
    errors: list[str] = []
    reg = load_registry(data_file)
    records = load_all(contributions_dir)

    by_id: dict[str, object] = {}
    for r in records:
        if r.id in by_id:
            errors.append(f"duplicate id: {r.id!r}")
        by_id[r.id] = r

    seen_seq: dict[int, str] = {}
    for r in records:
        if r.seq in seen_seq:
            errors.append(f"duplicate seq {r.seq}: {seen_seq[r.seq]!r} and {r.id!r}")
        else:
            seen_seq[r.seq] = r.id

    min_seq = min((r.seq for r in records), default=None)

    for r in records:
        for pid in r.parents:
            if pid not in by_id:
                errors.append(f"{r.id}: parent {pid!r} does not exist")
            elif by_id[pid].seq >= r.seq:
                errors.append(f"{r.id}: parent {pid!r} (seq {by_id[pid].seq}) "
                              f"must precede it (seq {r.seq})")
        for sid in r.supersedes:
            if sid not in by_id:
                errors.append(f"{r.id}: supersedes unknown id {sid!r}")
        if not r.parents:
            earlier = any(o.branch == r.branch and o.seq < r.seq for o in records)
            if not earlier and r.seq != min_seq:
                errors.append(f"{r.id}: branch {r.branch!r} starts with no parent "
                              f"(orphan root); give it a `parents:` fork point")
        for s in r.formula.symbols:
            if s not in reg.symbol_dims:
                errors.append(f"{r.id}: formula symbol {s!r} has no dimension in the registry")
        for p in r.predictions:
            if p.observation not in reg.observations:
                errors.append(f"{r.id}: prediction {p.name!r} references "
                              f"unknown observation {p.observation!r}")
        res = verify_record(r, reg)
        if not res.ok:
            bad = "; ".join(f"{c.name}: {c.detail}" for c in res.checks if not c.passed)
            errors.append(f"{r.id}: verification failed ({bad})")

    # cycle detection over the parent graph (defence-in-depth; the seq rule already
    # makes cycles impossible, but a future edit could break that)
    WHITE, GREY, BLACK = 0, 1, 2
    color: dict[str, int] = {}

    def visit(rid: str, path: list[str]) -> None:
        if rid not in by_id:
            return
        color[rid] = GREY
        for pid in by_id[rid].parents:
            if color.get(pid, WHITE) == GREY:
                errors.append(f"cycle in parents: {' -> '.join(path + [rid, pid])}")
            elif color.get(pid, WHITE) == WHITE:
                visit(pid, path + [rid])
        color[rid] = BLACK

    for r in records:
        if color.get(r.id, WHITE) == WHITE:
            visit(r.id, [])

    return errors


def main() -> None:
    ap = argparse.ArgumentParser(description="Lint the git-physica dataset.")
    ap.add_argument("--contributions", default="contributions")
    ap.add_argument("--data", default="data/physical_data.yaml")
    args = ap.parse_args()
    errors = lint(args.contributions, args.data)
    if errors:
        print(f"✗ {len(errors)} problem(s) in the dataset:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("✓ dataset OK")


if __name__ == "__main__":
    main()
