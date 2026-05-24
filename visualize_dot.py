"""Render the git-physica DAG as a Graphviz diagram (committable SVG/PNG).

A static companion to the interactive HTML page: shows the whole topology at a
glance — branches coloured, unification commits as diamonds, the unmerged
gravity / Standard-Model tips and quantum-gravity drafts highlighted. Unlike the
HTML page this renders without a browser, so the .svg can live in the repo.

Usage:
    python visualize_dot.py --out build/git-physica.dot
    dot -Tsvg build/git-physica.dot -o build/git-physica.svg
"""
from __future__ import annotations
import argparse
from pathlib import Path

from visualize import build_model
from verify.record import load_all
from verify.registry import load_registry

_BG = "#0d1117"


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def render_dot(model: dict) -> str:
    colors = model["colors"]
    lines = [
        "digraph physica {",
        f'  bgcolor="{_BG}"; rankdir=TB; nodesep=0.35; ranksep=0.55;',
        '  node [style="filled,rounded", shape=box, fontname="Helvetica",'
        ' fontsize=11, fontcolor="#0d1117", penwidth=1.5, margin="0.12,0.06"];',
        '  edge [color="#56606b", arrowsize=0.7, penwidth=1.3];',
        f'  label="git-physica — the history of physics as a commit DAG";'
        f' labelloc=t; fontcolor="#e6edf3"; fontname="Helvetica"; fontsize=20;',
    ]
    for n in model["nodes"]:
        col = colors.get(n["branch"], "#90a4ae")
        badge = ""
        passes = [b for b in n["badges"] if b["kind"] == "pass"]
        gaps = [b for b in n["badges"] if b["kind"] == "known_gap"]
        if passes:
            badge += f"\\n✓ {len(passes)} verified"
        if gaps:
            badge += "\\n⚠ known gap"
        label = f'[{n["year"]}] {n["author"]}{badge}'
        attrs = [f'label="{_esc(label)}"', f'fillcolor="{col}"']
        if n["merge"]:
            attrs += ['shape=diamond', 'penwidth=2']
        if n["tip"]:
            attrs += ['color="#f0883e"', 'penwidth=4', 'peripheries=2']
        if n["branch"] in ("string-theory", "loop-quantum-gravity"):
            attrs += ['style="filled,rounded,dashed"']
        lines.append(f'  "{n["id"]}" [{", ".join(attrs)}];')
    for e in model["edges"]:
        child_branch = next((n["branch"] for n in model["nodes"]
                             if n["id"] == e["child"]), None)
        col = "#a371f7" if e["merge"] else colors.get(child_branch, "#56606b")
        style = ' style=dashed' if e["merge"] else ""
        lines.append(f'  "{e["parent"]}" -> "{e["child"]}"'
                     f' [color="{col}"{style}];')
    lines.append("}")
    return "\n".join(lines) + "\n"


def generate(contributions_dir, data_file, out_path) -> str:
    reg = load_registry(data_file)
    model = build_model(load_all(contributions_dir), reg)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_dot(model), encoding="utf-8")
    return f"wrote DOT for {len(model['nodes'])} nodes to {out}"


def main() -> None:
    ap = argparse.ArgumentParser(description="Render the git-physica DAG as Graphviz DOT.")
    ap.add_argument("--contributions", default="contributions")
    ap.add_argument("--data", default="data/physical_data.yaml")
    ap.add_argument("--out", default="build/git-physica.dot")
    args = ap.parse_args()
    print(generate(args.contributions, args.data, args.out))


if __name__ == "__main__":
    main()
