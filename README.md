# git-physica

The history of motion & gravitation — Aristotle to General Relativity — told as
a git history where **each commit is a citable paper** and **every formula is
machine-verified** (dimensions, limiting cases, numerical predictions).

## Build the showcase history

    python -m venv .venv && .venv/bin/python -m pip install -e ".[dev]"
    .venv/bin/python build_history.py --out build/showcase

## Read it

    git -C build/showcase log --oneline         # the timeline ([YEAR] author: change)
    git -C build/showcase blame gravitation.tex # who set each term
    git -C build/showcase show <commit>         # a paper, as a diff
    cat build/showcase/TIMELINE.md              # full dated timeline + formulas

## Visualise it

An interactive HTML view of the whole DAG — a chronological timeline (Aristotle →
LIGO) with branch swimlanes, every node rendering its physicist, year, the actual
formula (via KaTeX), and its verification badges; merges and the unmerged
quantum-gravity tips are highlighted:

    python visualize.py --out build/git-physica.html
    xdg-open build/git-physica.html     # or open it in any browser

It is generated from `contributions/*.yaml` and runs the verification suite, so it
always matches the dataset. **Drag** the background to pan, **ctrl+scroll** (or the
toolbar) to zoom and fit-to-screen, and **click any node** to trace its lineage
(ancestors + descendants light up, the rest dims). Formulas are typeset with KaTeX
from a CDN, so the page needs internet the first time you open it.

For a browser-free, committable view there is also a static Graphviz diagram
([`docs/git-physica.svg`](docs/git-physica.svg)):

    python visualize_dot.py --out build/git-physica.dot
    dot -Tsvg build/git-physica.dot -o docs/git-physica.svg

![the git-physica DAG](docs/git-physica.svg)

## The unification DAG

Beyond the gravitation line, the history branches into the other pillars of
physics, joined by **real git merge commits** at each historic unification:

    git -C build/showcase log --all --graph --oneline

- electricity (Coulomb) + magnetism (Ørsted, Faraday) ──merge──► **Maxwell** (predicts c = 1/√(μ₀ε₀))
- mechanics + electromagnetism ──merge──► **special relativity**
- relativity + quantum (Planck→Bohr→Schrödinger→Heisenberg) ──merge──► **QED**
- QED + weak (Fermi) ──merge──► **electroweak**; + strong (Gell-Mann→QCD) ──merge──► **Standard Model**

**Gravity (GR) and the Standard Model are left as two unmerged branches** — quantum
gravity is the merge nobody has been able to make. That open state is asserted by a test.
- GR → **Schwarzschild** (black holes; predicts r_s = 2GM/c² ≈ 2953 m for the Sun) → **Lemaître/Hubble** (expanding universe) → **LIGO 2015** (gravitational waves) — the gravity line's reach to the present day.
- **string theory** and **loop quantum gravity** appear as two *unmerged draft branches* — rival attempts at quantum gravity, neither merged into the gravity line, the Standard Model, or each other. The merge is still open.

## A note on dates

git cannot represent pre-1970 dates in its date column (they are negative Unix
timestamps), and every figure here predates 1970. The build uses
`git fast-import`, which stores the *real* historical timestamp in each commit
object (see `git cat-file -p <commit>`), but `git log`'s date column renders
blank for them. The authoritative date is therefore surfaced three ways: a
`[YEAR]` prefix on every commit subject, a `Historical-Date:` trailer, and
`TIMELINE.md`.

## Add to it / develop

Adding a paper is just one YAML file in `contributions/` — see
[CONTRIBUTING.md](CONTRIBUTING.md). Before committing, run the gate:

    python lint.py                  # dataset integrity (ids, seq order, refs, cycles, verification)
    python -m pytest -q             # full test suite
    python build_history.py --out build/showcase

CI (`.github/workflows/ci.yml`) runs all of the above on every push.

## How it works

Curated `contributions/*.yaml` are the source of truth. `build_history.py`
replays them in chronological order (by `seq`), runs the verification suite
(`verify/`: dimensions, limiting cases, numerical predictions) on each, writes
the `.tex` formula files, and commits as the physicist with the historical date.
The build is deterministic: the same dataset produces byte-identical history.

The famous payoff: at the Newton commit, the Mercury perihelion prediction is
recorded as a 43''/century `known_gap` — the historical anomaly, sitting in the
verification output as an open ticket. At the Einstein general-relativity commit,
that same prediction passes: the gap closes.

See `docs/superpowers/specs/` for the design and `docs/superpowers/plans/` for
the implementation plan.
