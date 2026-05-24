<div align="center">

# ⚛️ git-physica

### The history of physics, as a `git` commit DAG.

**Every commit is a real paper. Every formula is machine-verified. Every great unification is a real `git merge`. And gravity has never been merged into the Standard Model — quantum gravity is the open PR.**

[![ci](https://github.com/katerinakosac51-creator/git-physica/actions/workflows/ci.yml/badge.svg)](https://github.com/katerinakosac51-creator/git-physica/actions/workflows/ci.yml)
[![pages](https://img.shields.io/badge/demo-live-2ea44f?logo=github)](https://katerinakosac51-creator.github.io/git-physica/)
![tests](https://img.shields.io/badge/tests-61_passing-3fb950)
![span](https://img.shields.io/badge/350_BCE_→_2015_CE-2369_years-e6b800)
[![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**▶ [Open the interactive timeline](https://katerinakosac51-creator.github.io/git-physica/)**

<img src="docs/git-physica.svg" width="760" alt="the git-physica DAG: Aristotle to LIGO, with the unification merges and the unmerged gravity / Standard-Model tips">

</div>

---

## The idea

Physics reads like a 2,300-year-old codebase: working approximations, edge-case bugs, and breaking refactors that keep the old commits valid in their domain. **git-physica makes that literal.** Each historic contribution — Aristotle, Kepler, Newton, Maxwell, Einstein, Dirac, the Standard Model — is one commit by that physicist, dated to the real publication year. New theories `supersede` old ones; unifications are **merge commits** of two branches; and the formulas + their predictions are checked by code at every step.

```
*   [1975] The Standard Model        ◄── unmerged with gravity (quantum gravity = open)
|\
| * [1973] Gross, Wilczek, Politzer (QCD)
* | [1967] Weinberg (electroweak)     ⊕ merge
...
*   [1865] Maxwell                    ⊕ merge of electricity + magnetism  (predicts c)
|\
| * [1831] Faraday
* | [1785] Coulomb
|/
* [350 BCE] Aristotle
```

## See it three ways

| | |
|---|---|
| **Interactive** | the [live page](https://katerinakosac51-creator.github.io/git-physica/) — chronological timeline, branch swimlanes, KaTeX-rendered formulas, verification badges; **drag** to pan, **ctrl+scroll** to zoom, **click a node** to trace its lineage |
| **Static** | [`docs/git-physica.svg`](docs/git-physica.svg) (above) — the whole DAG, browser-free, rendered by Graphviz |
| **As a git repo** | `python build_history.py --out build/showcase` then `git -C build/showcase log --all --graph --oneline` |

## What's actually verified

The claim "machine-verified" has teeth: a build **fails** if a formula is dimensionally inconsistent, a limiting case doesn't hold, or a prediction misses observation. 13 distinct predictions are checked against measured values:

| Commit | Prediction | Computed | Observed |
|---|---|---|---|
| Kepler | Earth's orbital period | 3.156e7 s | ✓ |
| **Newton** | Mercury anomalous precession | **0″ — known gap of 43″** | ⚠ *the open ticket* |
| Maxwell | speed of light `1/√(μ₀ε₀)` | 2.998e8 m/s | ✓ |
| Bohr | hydrogen ground state · Bohr radius · Rydberg | −13.61 eV · 5.29e-11 m · 1.097e7 /m | ✓✓✓ |
| Dirac | positron mass (antimatter) | = electron mass | ✓ |
| **GR (Einstein)** | Mercury precession · light deflection | **43″ — gap closes** · 1.75″ | ✓✓ |
| Schwarzschild | solar Schwarzschild radius | 2953 m | ✓ |
| Stefan / Wien | σ · Wien's b | 5.67e-8 · 2.898e-3 | ✓✓ |
| Compton | Compton wavelength | 2.426e-12 m | ✓ |

The headline is enforced by a test: **Mercury's 43″/century anomaly is recorded as a `known_gap` on the Newton commit and closes (`pass`) on the Einstein general-relativity commit.**

## Quick start

```bash
git clone https://github.com/katerinakosac51-creator/git-physica
cd git-physica
python -m venv .venv && .venv/bin/pip install -r requirements.txt

.venv/bin/python lint.py                              # validate the dataset
.venv/bin/python -m pytest -q                         # 61 tests
.venv/bin/python build_history.py --out build/showcase # the verified git history
.venv/bin/python visualize.py --out build/page.html    # the interactive view
```

## The unification DAG

Beyond the gravitation line, the history branches into the other pillars of physics and rejoins at the historic unifications — each a real merge commit:

- electricity (Coulomb) + magnetism (Ørsted, Faraday) → **Maxwell** *(light **is** electromagnetism — predicts c)*
- mechanics + electromagnetism → **special relativity**
- electromagnetism + thermodynamics (Carnot→Boltzmann→Stefan→Wien) → **Planck** *(the quantum is born from a merge)*
- quantum + special relativity → **Dirac** *(predicts antimatter)* → **QED** → **electroweak** (+ Higgs, + Fermi's weak force) → **Standard Model** (+ QCD)
- gravity → Schwarzschild → Lemaître/Hubble → **LIGO 2015** *(gravitational waves)*

**Gravity and the Standard Model are two unmerged tips**, with **string theory** and **loop quantum gravity** dangling as rival draft branches. Nobody has merged them — and a test asserts it.

## How it works

Curated `contributions/*.yaml` are the single source of truth — one record per paper. `build_history.py` sorts them chronologically, runs the verification suite (`verify/`: dimensions, limiting cases, numeric predictions) on each, and replays them into a real git history via `git fast-import`, committing **as the physicist** with the **historical date**. The build is deterministic: the same dataset produces byte-identical history.

> **A note on dates:** git can't represent pre-1970 dates in its date column (and *everyone* here predates 1970). The build stores the real historical timestamp in each commit object (`git cat-file -p` proves it), and surfaces the date where git can show it — the `[YEAR]` subject prefix, a `Historical-Date:` trailer, and `TIMELINE.md`.

## Add a paper

It's one YAML file — see **[CONTRIBUTING.md](CONTRIBUTING.md)**. Run `python lint.py && python -m pytest -q` before committing; CI runs the full gate (lint → tests → build → render) on every push. Obvious next additions: Noether is in, but optics depth, neutrino mass, the CMB, and the 1998 accelerating universe are not — all just more YAML.

## Honest limitations

- Field-theoretic equations (Maxwell's, Schrödinger, QED, the SM gauge group) are recorded **structurally** — their physics rides in the narrative + numeric predictions, not a from-axioms derivation. The project never claims a derivation it doesn't perform.
- It is a faithful **skeleton** of physics, not every pivotal paper (that's unbounded). The architecture scales to all of it.

## License

[MIT](LICENSE) · built with [Claude Code](https://claude.com/claude-code)
