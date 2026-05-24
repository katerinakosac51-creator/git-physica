# git-physica v2 — the unification DAG

> Extension of the v1 plan. v1 delivered one linear lineage (Aristotle→GR) on `main`.
> v2 adds parallel domain branches joined by **real git merge commits** at historic
> unifications, fixes the Aristotle BCE date, and ends with gravity (GR) and the
> Standard Model as two **unmerged** tips — the honest "quantum gravity is still open" state.

**All hard parts are prototyped and verified** (see commit history / session): fast-import
merge commits produce real 2-parent merges; BCE dates import and display via `[N BCE]`
subject prefix; the dimension system extends to current `I`; and the new predictions compute
correctly — Maxwell `c=1/√(μ₀ε₀)=2.998e8`, Bohr `E₁=−13.606 eV`, Coulomb→force, Planck E=hν→energy.

## Target topology (the DAG)

```
mechanics:   Aristotle → Galileo → Kepler → Newton → Lagrange → Hamilton ─┐
                                                                           │
electricity: Coulomb ───────────┐                                         │
                                 ├─► Maxwell (MERGE: E+M) = electromagnetism│
magnetism:   Ørsted → Faraday ──┘                          │              │
                                                            │              │
                              special relativity (MERGE: mechanics + EM) ◄─┴──┘
                                          │
                            ┌─────────────┴───────────────┐
                            ▼                              ▼
                          GR (gravity)            QED (MERGE: SR + quantum)
                       [UNMERGED TIP]                      │
quantum: Planck→Bohr→deBroglie→Schrödinger→Heisenberg ─────┘
                                                           │
                              electroweak (MERGE: QED/EM + weak[Fermi])
                                                           │
                              Standard Model (MERGE: electroweak + strong[Gell-Mann→QCD])
                                                  [UNMERGED with GR]
```

Two open tips remain — **GR** and the **Standard Model** — never merged: quantum gravity,
represented honestly as the absent merge.

## Schema additions (`verify/record.py`)

Two optional fields on a contribution (both default to the linear v1 behaviour):

- `branch: str = "main"` — which ref the commit lands on.
- `parents: list[str] = []` — explicit parent contribution **ids**. First = primary (`from`),
  rest = merge parents. When empty, the parent is the previous commit on the same `branch`
  (linear continuation); the very first record overall is the root (no parent).

Validation: every id in `parents` must belong to a record with a smaller `seq` (parents precede
children — seq is a topological order). A record on a non-`main` branch whose branch has no prior
commit MUST declare `parents` (its fork point).

`date` may now be either `"YYYY-MM-DD"` (CE) or `"<N> BCE"` (e.g. `"350 BCE"`).

## Engine tasks

### Task E1 — extend dimensions + BCE dates (TDD)
- `verify/registry.py::parse_dimension`: add base dims `I` (current) and `Θ` (temperature) to
  `_BASE` (`from sympy.physics.units import current, temperature`; map `"I"`/`"Θ"`). Token regex
  becomes `([MLTIΘ])`. Tests: `parse_dimension("I T")` (charge) and `"M L^3 T^-4 I^-2"` (Coulomb k)
  resolve; Coulomb `k*q1*q2/r**2` with those symbol dims checks as force `M L T^-2`.
- `build_history.py`: replace `_unix_seconds`/`_year` with BCE-aware versions:
  ```python
  _AVG_YEAR = 31556952  # seconds in a mean Gregorian year (for pre-CE ordering)
  def _is_bce(s): return s.strip().endswith("BCE")
  def _unix_seconds(s):
      s = s.strip()
      if _is_bce(s):
          return -int(s[:-3].strip()) * _AVG_YEAR
      from datetime import date
      y, m, d = (int(x) for x in s.split("-"))
      return (date(y, m, d) - _EPOCH).days * 86400 + 12 * 3600
  def _year(s):
      s = s.strip()
      return s if _is_bce(s) else s.split("-")[0]   # "350 BCE" or "1687"
  ```
  Tests: a `"350 BCE"` record gets a negative ts and `[350 BCE]` subject; CE still works.

### Task E2 — branch + merge support in the build (TDD)
Rewrite `_build_stream` to honour `branch`/`parents`, tracking `tip: dict[str,int]` and
`id_to_mark: dict[str,int]`. Each commit targets `refs/heads/<branch>`; parents come from
`parents` (resolved via `id_to_mark`) or the branch tip. Merge commits emit `from :A` + one
`merge :B` per extra parent. Derived files (PREDICTIONS.md/TIMELINE.md/CITATIONS.bib) are a
**global rollup of all records with seq ≤ current** (always written in full, so no merge
conflicts). After import, `symbolic-ref HEAD refs/heads/main` + `reset --hard`.
Tests (fixtures): a two-branch merge produces a commit with 2 parents (`git rev-list --parents`),
`git log --all --graph` shows the merge, and the build stays deterministic.

Prototype already proven:
```
commit refs/heads/main      # Coulomb forks electricity from a main root, etc.
... author <name> <ts> +0000
from :<primary> ; merge :<other>
M 100644 inline <file> ; data <n> ; <content>
```

## Registry additions (`data/physical_data.yaml`)
Add symbols (with new dims): `q: "I T"`, `k_e: "M L^3 T^-4 I^-2"`, `nu: "T^-1"`, `h: "M L^2 T^-1"`,
`p: "M L T^-1"`, `lambda: "L"`, `E: "M L^2 T^-2"`, `mu0`, `eps0`, `m_e`, `hbar`, etc. as needed.
Add constants: `mu0: 1.25663706212e-6`, `eps0: 8.8541878128e-12`, `m_e: 9.1093837015e-31`,
`elem_charge: 1.602176634e-19`, `planck_h: 6.62607015e-34`.
Add observations:
```yaml
  speed_of_light_m_s: { value: 2.998e8, tolerance: 1.0e6 }
  hydrogen_ground_state_eV: { value: -13.6056, tolerance: 0.01 }
```

## Dataset (new records) — accurate, verification-gated

Each below is one record; exact YAML provided in execution. Computable predictions noted.

**electromagnetism**
- `coulomb-1785` (branch electricity, parents []? — forks from a main commit; parent = `newton-1687-gravitation` era is wrong, so fork electricity from the earliest sensible main commit; use `parents: [kepler-1619-third-law]` purely as a graph fork point OR start electricity as its own root). Decision: electricity & magnetism each fork from the mechanics root `aristotle-physica` (everything descends from "natural philosophy"). `F = k_e q_1 q_2/r^2`, dims `M L T^-2`, dimensional check only.
- `oersted-1820` (branch magnetism, parents [aristotle-physica]) — current deflects a compass; structural.
- `faraday-1831` (branch magnetism) — induction `EMF = -dΦ/dt`; structural.
- `maxwell-1865` (branch em, **parents [coulomb-1785, faraday-1831]** = MERGE) — Maxwell's equations
  (structural). Prediction `speed_of_light`: `1/sqrt(mu0*eps0)` → 2.998e8 (pass). **This is the
  first unification and its prediction — light IS electromagnetism — is the payoff.**

**quantum** (branch quantum; first commit parents from a main/em commit)
- `planck-1900` — `E = h nu`, dims `M L^2 T^-2` (dimensional check, no charge).
- `bohr-1913` — `E_n = -m_e e^4/(8 eps0^2 h^2 n^2)`; prediction `hydrogen_ground_state`:
  `-m_e*elem_charge**4/(8*eps0**2*planck_h**2*elem_charge)` (eV) → -13.606 (pass).
- `de-broglie-1924` — `lambda = h/p`, dims `L`.
- `schrodinger-1926` — wave equation (structural).
- `heisenberg-1927` — `Δx Δp ≥ ħ/2` (structural).

**the grand merges**
- Rewire `einstein-1905-sr-energy`: add `parents: [hamilton-1834-dynamics, maxwell-1865]` →
  SR becomes the **mechanics ⊕ electromagnetism** merge (reconciling Galilean mechanics with
  Maxwell's constant c). Keeps its existing series `reduces_to`. (It stays on `main`.)
- `qed-1948` (branch main? or qft) **parents [einstein-1905-sr-energy, dirac-or-heisenberg]** —
  QED = quantum ⊕ EM ⊕ SR (structural).
- `fermi-1933` (branch weak, parents [a quantum commit]) — weak interaction (structural).
- `electroweak-1967` **parents [qed-1948, fermi-1933]** — EM ⊕ weak (structural). Optional
  prediction skipped (W mass needs messy inputs).
- `gell-mann-1964` (branch strong) + `qcd-1973` — quarks / strong force (structural).
- `standard-model-1975` **parents [electroweak-1967, qcd-1973]** — the grand synthesis
  (structural). **Left UNMERGED with GR.**

GR (`einstein-1915-gr`) remains on `main`, unmerged from the Standard-Model line. The two open
tips are the artifact's honest ending.

## Aristotle BCE fix
Change `contributions/0010-aristotle-physica.yaml` `date` to `"350 BCE"` (citation already says
c. 350 BCE). Build then shows `[350 BCE] Aristotle` and orders him before all CE records.

## Acceptance additions (`tests/test_acceptance.py`)
- `test_maxwell_is_a_merge_unifying_E_and_M`: the maxwell commit has 2 parents; predicts c≈2.998e8 (pass).
- `test_special_relativity_merges_mechanics_and_em`: SR commit has ≥2 parents incl. the maxwell line.
- `test_gravity_and_standard_model_are_unmerged`: GR tip and SM tip exist and neither is an
  ancestor of the other (`git merge-base --is-ancestor` both false) — quantum gravity is open.
- `test_aristotle_is_bce`: oldest commit subject starts with `[350 BCE]`.
- Existing v1 acceptance tests must still pass.

## Honesty
All unification *merge* commits whose equations are tensor/operator/field-theoretic are
`structural` (`sympy: "1"`); their physics is carried by narrative + (where closed-form)
numeric predictions (Maxwell c, Bohr energy). No record claims a derivation it doesn't perform.
The two unmerged tips are labelled as the open quantum-gravity problem, not a solved unification.
