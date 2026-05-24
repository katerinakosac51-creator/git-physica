# git-physica — Design Spec

**Date:** 2026-05-24
**Status:** Approved (brainstorming complete) — pending implementation plan
**Working name:** `git-physica`

## 1. Concept

A *reproducible git history* that tells the evolution of one physics lineage —
**motion & gravitation, from Aristotle to General Relativity** — as ~15–25
commits, where **each commit is a real, citable contribution** by a historical
physicist.

The git history itself is the artifact:

- `git log` reads as a ~2,300-year timeline of physics.
- `git blame gravitation.tex` attributes the current form of every term to the
  paper responsible for it.
- `git show <commit>` shows a physicist's contribution rendered as a diff
  (e.g. Newton's `F = GmM/r²` replaced by Einstein's `G_μν + Λg_μν = κT_μν`).

This directly satisfies the two driving requirements:

1. **See physics formulas being adjusted, meticulously and precisely** — formulas
   are the tracked, diffed content, and correctness is machine-verified.
2. **Map existing scientific papers onto it** — every commit carries a full
   citation; the history *is* a chronological, blameable bibliography.

## 2. Decisions locked during brainstorming

| Fork | Decision |
|------|----------|
| **Tracked content** | Symbolic formulas (LaTeX, diffable). Papers attach as commit metadata. |
| **Scope (first build)** | One deep lineage done impeccably: motion & gravitation (Aristotle → Galileo → Kepler → Newton → Lagrange/Hamilton → Einstein SR/GR). |
| **Supersession model** | Replace + record the limit. The file holds the current best formulation; commits replace the prior formula; the `Reduces-To` trailer records the limiting-case relationship (e.g. GR → Newton when v≪c, Φ≪c²). This governs *genuine supersessions*; mathematically-equivalent reformulations (Lagrangian/Hamiltonian) coexist instead — see §5. |
| **Verification rigor** | Full numerical reproduction — see §8 caveat for its realistic meaning. Dimensional consistency + limit-reduction checks + numerical predictions vs. observation. |
| **History production** | Dataset-generated. Curated YAML records are the source of truth; a build script deterministically replays them into the showcase git repo, running checks at each commit. |

## 3. Two-layer architecture

```
SOURCE REPO (this repo — hand-edited, normal git)
  contributions/*.yaml      curated source of truth, one file per commit
  verify/                   verification library (dimensions, limits, predictions)
  data/observations.yaml    oracle of observational constants
  build_history.py          deterministic replayer
  tests/                    TDD suite for verify/ + build
  docs/

            │  build_history.py
            ▼

SHOWCASE REPO (generated artifact — never hand-edited)
  git history with correct historical dates + authors,
  formula files that evolve commit-by-commit,
  green checks at every commit.
```

- The **source repo** is where all work happens; it is a normal git repo with
  ordinary commit dates.
- The **showcase repo** is a build output. Same dataset ⇒ byte-identical history
  (sorted inputs, fixed committer dates/timezone). It can be regenerated at any
  time and is never edited by hand.

## 4. Data model — the contribution record

One YAML per commit, named `contributions/NNNN-author-work.yaml`:

```yaml
id: newton-1687-gravitation
seq: 40
author:
  name: Isaac Newton
  email: newton@principia.example     # synthetic, for git authorship
date: "1687-07-05"                     # historical pub date → GIT_AUTHOR_DATE
citation:
  reference: "Newton, I. (1687). Principia, Book III, Prop. VII."
  doi: null                            # pre-DOI → stable archival URL instead
  url: "https://archive.org/..."
target: gravitation                    # which formula file this edits
formula:
  latex: "F = G\\,\\frac{m_1 m_2}{r^2}"
  sympy: "G*m1*m2/r**2"                # machine-checkable expression
  dimensions: "M L T^-2"               # for dimensional homogeneity check
supersedes: [kepler-1619-third-law]    # prior record(s) this replaces/subsumes
reduces_to: null                       # what THIS reduces to in a limit
                                       #   (GR's record will set this → newton-1687)
regime: "v << c, weak field"
predictions:
  - name: mercury_perihelion
    computed: "532 arcsec/century"     # Newtonian value
    observed: "574 arcsec/century"
    status: known_gap                  # the 43″ anomaly = open ticket GR closes
    note: "Unexplained 43''/century; resolved by einstein-1915."
narrative: >
  Unifies terrestrial and celestial motion under a single inverse-square law…
```

This single record drives all three outputs: the **file content** (`formula.latex`),
the **commit** (message + trailers + `date` + `author`), and the **verification**
(`sympy` / `dimensions` / `predictions`).

## 5. Showcase repo layout & commit format

```
gravitation.tex          # the headline file — watch it evolve, Aristotle → GR
motion.tex               # kinematics / dynamics (Galileo d∝t², Newton's laws)
formalism/
  lagrangian.tex         # equivalent REFORMULATIONS of Newtonian mechanics —
  hamiltonian.tex        #   coexist & cross-link; NOT supersessions, so they
                         #   do not replace gravitation.tex
PREDICTIONS.md           # current era's prediction-vs-observation table
                         #   (regenerated each commit)
CITATIONS.bib            # accumulates every source
```

**Why Lagrangian/Hamiltonian coexist rather than replace:** they are
mathematically equivalent reformulations of Newtonian mechanics, not
supersessions. They live in separate files, cross-referenced, and none deletes
`gravitation.tex`. (The replace-with-`Reduces-To` model applies to genuine
supersessions like Galileo→Newton and Newton→Einstein.)

**Commit message format** (author + author-date set to the historical values):

```
Principia: gravity as a universal inverse-square force

Unifies terrestrial and celestial motion under one inverse-square law…

Supersedes: kepler-1619-third-law
Reduces-To: (none)
Regime: weak field, v≪c
Citation: Newton, I. (1687). Principia, Book III.
Verified: dimensions✓ limits✓ mercury(known_gap:43″)
```

For the GR commit the trailer reads `Reduces-To: F=GmM/r² when v≪c, Φ≪c²`.

## 6. Verification library (`verify/`)

Runs at every commit during the build, and in CI over the whole dataset:

- **dimensions** — dimensional-homogeneity check of each `formula.sympy` against
  its declared `dimensions`, via `sympy.physics.units`.
- **limits** — for any record with a `reduces_to`, symbolically take the stated
  limit of the new formula and assert it recovers the referenced prior formula.
- **predictions** — compute each prediction numerically and compare to
  `data/observations.yaml` within tolerance:
  - `status: pass` must match observation.
  - `status: known_gap` must **reproduce the documented gap** — the historical
    anomaly is asserted *positively* (e.g. the Newton commit must show the
    43″/century Mercury gap; the Einstein commit must close it).

## 7. Build pipeline (`build_history.py`)

1. Load and sort all `contributions/*.yaml` by `seq` / `date`.
2. `git init` a clean showcase repo.
3. For each record, in order:
   a. **Verify** (dimensions; limits vs. already-applied prior formulas;
      predictions). Abort the build on any failed check — *except* a documented
      `known_gap`, which must reproduce.
   b. Write/replace the target formula file(s); regenerate `PREDICTIONS.md`;
      append `CITATIONS.bib`.
   c. Commit with the synthesized message + trailers, the physicist as author,
      and the historical date as the commit timestamp.
4. Emit a build report.

Determinism: identical dataset ⇒ byte-identical history (sorted inputs, pinned
committer identity, dates, and timezone).

**Date mechanism (decided during execution):** the local git (2.47) rejects
pre-1970 dates via `git commit` and renders them blank in `git log` (negative
Unix timestamps). Every figure in the lineage predates 1970, so the build emits
a `git fast-import --date-format=raw-permissive` stream, which stores the *real*
negative timestamp in the commit object (confirmed via `git cat-file -p`; build
remains deterministic). Because `git log`'s date column still can't display it,
the authoritative date is also surfaced where git can show it: a `[YEAR]` prefix
on each commit subject (so `git log --oneline` reads as a true timeline), a
`Historical-Date:` trailer, and a generated `TIMELINE.md`.

## 8. Honest scope caveats

- **"Full numerical reproduction" means: reproduces the right predictions and the
  documented limits — not a from-axioms symbolic derivation of all of physics.**
  Deriving Newtonian gravity from the full Einstein field equations symbolically
  is a research-grade task. We encode the standard linearized / slow-motion
  limiting form (textbook level) and verify the *number* comes out right
  (Mercury 43″/century, light deflection 1.75″). That is the realistic meaning
  of "meticulous" for this project.
- **Pre-DOI sourcing:** Aristotle, Galileo, Kepler, Newton have no DOI; they use
  stable archival references / URLs. Only modern works (Einstein 1915 onward)
  carry real DOIs.

## 9. Testing strategy (TDD)

Build the `verify/` library and the pipeline **test-first** against a tiny
2–3-record *fixture* lineage before curating real physics. The real dataset is
then validated by the same suite.

**Headline acceptance test:** checkout the Newton commit → Mercury perihelion gap
= 43″/century; checkout the Einstein commit → the gap closes.

## 10. MVP slice

The entire first build is the motion-&-gravitation lineage (~15–25 commits,
Aristotle → GR) with the three checks, generated deterministically. Breadth
(electromagnetism, thermodynamics, quantum, and unifications-as-git-merges) is
explicitly **out of scope** for the first build and is reached later by adding
lineages.

## 11. Tech stack

- **Python 3** + **SymPy** (symbolic formulas, dimensional analysis, limits) and
  **NumPy** (numerical predictions).
- **PyYAML** for the contribution records.
- **pytest** for the TDD suite.
- Git plumbing driven from Python (subprocess with `GIT_*_DATE` env) in
  `build_history.py`.

## 12. Out of scope (first build)

- Additional physics domains and branch/merge unifications.
- A rendered website / interactive viewer (the git CLI is the interface).
- LaTeX → image rendering of formulas (text LaTeX in files is sufficient).
