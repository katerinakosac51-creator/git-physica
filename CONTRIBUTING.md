# Contributing to git-physica

Adding physics is the whole point — and it's **just adding one YAML file** to
`contributions/`. The verification suite and `lint.py` keep you honest.

## Add a contribution in 4 steps

1. **Copy the template below** into `contributions/NNNN-short-name.yaml`. The
   `NNNN` prefix is only for human sorting; the `seq:` field is what actually
   orders the history.

2. **Pick a `seq`** that places the commit in chronological order. `seq` must be
   unique and every `parents`/`supersedes` id you reference must have a *smaller*
   `seq` (parents come before children). Leave gaps (10, 20, 30…) so you can
   insert later.

3. **Choose how it connects:**
   - `branch:` — which lane it lives on (defaults to `main`, the
     mechanics→gravity line). A new domain gets its own branch name.
   - `parents:` — leave empty for a linear step on the same branch; list one id
     to fork a new branch; list **two or more** ids to make a **merge commit**
     (a unification). The first id is the primary parent.

4. **Run the checks** before committing:

       python lint.py                                   # dataset integrity
       python -m pytest -q                              # full suite
       python build_history.py --out build/showcase     # the history builds

## Verified vs. structural records

- If the formula is a clean algebraic relation, give it a real `sympy` form and
  `dimensions`; the dimensional check will verify it. Add `predictions` with a
  closed-form `compute` expression (in registry constants) and an `observation`
  to verify it against a measured value. This is preferred — it's the project's
  reason to exist.
- If the equation is tensor/operator/field-theoretic (Maxwell's equations,
  Schrödinger, the Standard Model gauge group), record it **structurally**:
  `sympy: "1"`, `dimensions: "1"`, `symbols: []`. Its physics then rides in the
  LaTeX, the narrative, and any numeric `predictions`. Don't fake a derivation
  the code doesn't perform.

New constants, symbol dimensions, and observed values go in
`data/physical_data.yaml`. Dimension tokens are `M L T I K` (mass, length, time,
current, temperature), e.g. `"M L T^-2"` or `"I T"` (charge).

## Template

```yaml
id: surname-YEAR                 # unique, kebab-case
seq: 0                           # unique; parents must have a smaller seq
author: { name: Full Name, email: handle@place.example }
date: "1687-07-05"               # "YYYY-MM-DD" or "<N> BCE"
citation:
  reference: "Author (year). Title. Journal vol:page."
  doi: null                      # or "10.xxxx/..."
  url: null                      # or an archival link
target: topic                    # which <topic>.tex file this edits
branch: main                     # optional; default "main"
parents: []                      # optional; [] = linear, [id] = fork, [a, b] = merge
formula:
  latex: "F = G\\frac{m_1 m_2}{r^2}"   # rendered in the HTML view
  sympy: "G*m1*m2/r**2"                # "1" if structural
  dimensions: "M L T^-2"               # "1" if structural
  symbols: [G, m1, m2, r]              # [] if structural
supersedes: []                   # ids this replaces (must exist)
reduces_to: null                 # or a limiting-case check (see verify/limits.py)
regime: "where this law applies"
predictions:                     # [] if none
  - name: some_quantity
    compute: "2*G*M/c**2"        # closed form in registry constants
    observation: some_observation_key
    status: pass                 # or known_gap (with a `gap:` magnitude)
narrative: "One or two sentences on what changed and why."
```
