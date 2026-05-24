"""Generate a self-contained interactive HTML visualisation of the git-physica DAG.

Reads contributions/*.yaml, runs the verification suite on each record, and emits
one standalone HTML file: a git-style commit graph laid out on a chronological
timeline (oldest at top), where every node renders the physicist, the year, the
actual formula (via KaTeX), and its verification badges. Branches are coloured
swimlanes; merges and the unmerged quantum-gravity tips are highlighted.

Usage:  python visualize.py --out build/git-physica.html
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

from verify.record import load_all, Contribution
from verify.registry import load_registry
from verify.runner import verify_record


def _year_sort(date: str) -> float:
    """Chronological sort key. '350 BCE' -> -350; '1687-07-05' -> 1687.x"""
    s = date.strip()
    if s.endswith("BCE"):
        return -int(s[:-3].strip())
    parts = s.split("-")
    y = int(parts[0])
    frac = 0.0
    if len(parts) >= 3:
        frac = (int(parts[1]) - 1) / 12 + (int(parts[2]) - 1) / 372
    return y + frac


def _year_label(date: str) -> str:
    s = date.strip()
    return s if s.endswith("BCE") else s.split("-")[0]


# Branch column order (left -> right) and colour palette.
_BRANCH_ORDER = [
    "main", "thermo", "electricity", "magnetism", "em", "symmetry",
    "quantum", "weak", "gauge", "strong", "qft",
    "string-theory", "loop-quantum-gravity",
]
_BRANCH_COLOR = {
    "main": "#e6b800", "thermo": "#e2574c", "electricity": "#4fc3f7",
    "magnetism": "#7e57c2", "em": "#29b6f6", "symmetry": "#aed581",
    "quantum": "#26c6da", "weak": "#ec407a", "gauge": "#8d6e63",
    "strong": "#ff7043", "qft": "#66bb6a",
    "string-theory": "#bdbdbd", "loop-quantum-gravity": "#9e9e9e",
}
_DEFAULT_COLOR = "#90a4ae"


def build_model(contributions: list[Contribution], reg) -> dict:
    """Turn the dataset into the JSON model the page renders."""
    by_id = {c.id: c for c in contributions}
    # branch tips = the latest (highest seq) record on each branch
    last_on_branch: dict[str, str] = {}
    for c in sorted(contributions, key=lambda c: c.seq):
        last_on_branch[c.branch] = c.id

    tip_label = {
        last_on_branch.get("main"): "GRAVITY — unmerged",
        last_on_branch.get("qft"): "STANDARD MODEL — unmerged",
        last_on_branch.get("string-theory"): "quantum-gravity draft",
        last_on_branch.get("loop-quantum-gravity"): "quantum-gravity draft",
    }

    nodes = []
    edges = []
    for c in contributions:
        result = verify_record(c, reg)
        badges = []
        for p in c.predictions:
            mark = "✓" if p.status == "pass" else "⚠"
            badges.append({"text": f"{mark} {p.name.replace('_', ' ')}",
                           "kind": p.status})
        parents = list(c.parents) if c.parents else []
        is_merge = len(parents) >= 2
        nodes.append({
            "id": c.id,
            "branch": c.branch,
            "year": _year_label(c.date),
            "sort": _year_sort(c.date),
            "author": c.author.name,
            "latex": c.formula.latex,
            "target": c.target,
            "regime": c.regime,
            "ok": result.ok,
            "merge": is_merge,
            "badges": badges,
            "tip": tip_label.get(c.id, ""),
        })
        # edges: explicit parents, else the previous (lower-seq) commit on the same branch
        if parents:
            for i, pid in enumerate(parents):
                if pid in by_id:
                    edges.append({"child": c.id, "parent": pid,
                                  "merge": i > 0})
        else:
            prev = None
            for o in sorted(contributions, key=lambda x: x.seq):
                if o.branch == c.branch and o.seq < c.seq:
                    prev = o.id
            if prev:
                edges.append({"child": c.id, "parent": prev, "merge": False})

    branches = [b for b in _BRANCH_ORDER if any(n["branch"] == b for n in nodes)]
    branches += sorted({n["branch"] for n in nodes} - set(branches))
    colors = {b: _BRANCH_COLOR.get(b, _DEFAULT_COLOR) for b in branches}
    return {"nodes": nodes, "edges": edges, "branches": branches, "colors": colors}


_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>git-physica — the history of physics as a git DAG</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css"
      integrity="sha384-n8MVd4RsNIU0tAv4ct0nTaAbDJwPJzDEaqSD1odI+WdtXRGWt2kTvGFasHpSy3SV" crossorigin="anonymous">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"
        integrity="sha384-XjKyOOlGwcjNTAIQHIpgOno0Hl1YQqzUOEleOLALmuqehneUG+vnGctmUb0ZY0l8" crossorigin="anonymous"></script>
<style>
  :root { --bg:#0d1117; --panel:#161b22; --ink:#e6edf3; --muted:#8b949e; --line:#30363d; }
  * { box-sizing: border-box; }
  body { margin:0; background:var(--bg); color:var(--ink);
         font:14px/1.45 ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,sans-serif; }
  header { padding:22px 28px 14px; border-bottom:1px solid var(--line); position:fixed; top:0;
           left:0; right:0; background:#0d1117; z-index:5; }
  h1 { margin:0 0 4px; font-size:21px; letter-spacing:.2px; }
  h1 .mono { font-family:ui-monospace,SFMono-Regular,Menlo,monospace; color:#58a6ff; }
  header p { margin:0; color:var(--muted); font-size:13px; }
  #legend { display:flex; flex-wrap:wrap; gap:6px 14px; margin-top:10px; font-size:12px; }
  #legend span { display:inline-flex; align-items:center; gap:5px; color:var(--muted); }
  #legend i { width:11px; height:11px; border-radius:3px; display:inline-block; }
  #wrap { position:relative; cursor:grab; }
  #wrap.panning { cursor:grabbing; }
  .node { cursor:auto; }
  svg#edges { position:absolute; inset:0; width:100%; height:100%; pointer-events:none; }
  #nodes { position:relative; }
  .node { position:absolute; width:300px; transform:translateY(-50%);
          background:var(--panel); border:1px solid var(--line); border-left-width:4px;
          border-radius:9px; padding:9px 12px; box-shadow:0 2px 10px #0006; }
  .node .hd { display:flex; align-items:baseline; gap:8px; }
  .node .yr { font-family:ui-monospace,monospace; font-size:12px; color:#fff;
              background:#21262d; padding:1px 7px; border-radius:20px; white-space:nowrap; }
  .node .who { font-weight:650; }
  .node .tgt { margin-left:auto; font-size:11px; color:var(--muted);
               font-family:ui-monospace,monospace; }
  .node .formula { margin:7px 0 2px; overflow-x:auto; overflow-y:hidden; padding-bottom:2px; }
  .node .formula .katex { font-size:1.02em; }
  .node .meta { display:flex; flex-wrap:wrap; gap:5px; margin-top:6px; align-items:center; }
  .badge { font-size:11px; padding:1px 7px; border-radius:20px; border:1px solid; }
  .badge.pass { color:#3fb950; border-color:#23612e; background:#0f2913; }
  .badge.known_gap { color:#d29922; border-color:#5c4611; background:#2b2106; }
  .badge.merge { color:#a371f7; border-color:#3b2a63; background:#1a1029; }
  .tiplabel { font-size:10.5px; letter-spacing:.4px; text-transform:uppercase; font-weight:700;
              padding:1px 7px; border-radius:4px; }
  .node.tip { box-shadow:0 0 0 2px #f0883e88, 0 2px 14px #0008; }
  .node.draft { opacity:.82; border-style:dashed; }
  .node .regime { color:var(--muted); font-size:11px; margin-top:5px; }
  footer { color:var(--muted); padding:18px 28px 40px; border-top:1px solid var(--line);
           font-size:12.5px; }
  code { font-family:ui-monospace,monospace; color:#79c0ff; }
  .node { transition:opacity .15s; }
  #toolbar { position:fixed; right:14px; bottom:14px; z-index:6; display:flex; gap:6px;
             align-items:center; background:#161b22e0; border:1px solid var(--line);
             border-radius:9px; padding:6px 9px; }
  #toolbar button { background:#21262d; color:var(--ink); border:1px solid var(--line);
                    border-radius:6px; padding:3px 10px; cursor:pointer;
                    font:13px ui-monospace,monospace; }
  #toolbar button:hover { background:#30363d; }
  #toolbar .hint { color:var(--muted); font-size:11px; margin-left:6px; max-width:340px; }
</style>
</head>
<body>
<header>
  <h1><span class="mono">git-physica</span> — the history of physics as a commit DAG</h1>
  <p>Each commit is a real paper · formulas &amp; predictions are machine-verified · the great unifications are git&nbsp;merges · gravity and the Standard Model never merge — quantum gravity is the open PR.</p>
  <div id="legend"></div>
</header>
<div id="toolbar">
  <button id="zfit" title="fit to screen">Fit</button>
  <button id="z1" title="actual size">1:1</button>
  <button id="zout" title="zoom out">−</button>
  <button id="zin" title="zoom in">+</button>
  <span class="hint">ctrl+scroll to zoom · drag background to pan · click a node to trace its lineage</span>
</div>
<div id="wrap"><svg id="edges"></svg><div id="nodes"></div></div>
<footer>
  Generated from <code>contributions/*.yaml</code> by <code>visualize.py</code>.
  Orange-ringed nodes are unmerged branch tips. ⚠ marks the Mercury anomaly recorded as a
  <code>known_gap</code> at Newton; ✓ marks a numeric prediction confirmed against observation.
</footer>
<script id="data" type="application/json">__DATA__</script>
<script>
const DATA = JSON.parse(document.getElementById('data').textContent);
const COLW = 340, ROW = 156, PADX = 40, PADY = 70, NODE_W = 300;
const order = DATA.branches;
const colX = {}; order.forEach((b,i)=> colX[b] = PADX + i*COLW + NODE_W/2);

// chronological rows (oldest first)
const nodes = DATA.nodes.slice().sort((a,b)=> a.sort - b.sort);
const yOf = {}; nodes.forEach((n,i)=> yOf[n.id] = PADY + i*ROW);
const xOf = {}; nodes.forEach(n=> xOf[n.id] = colX[n.branch]);

const W = PADX*2 + (order.length-1)*COLW + NODE_W;
const H = PADY + nodes.length*ROW + 40;
const wrap = document.getElementById('wrap');
wrap.style.width = W+'px'; wrap.style.height = H+'px';
// the header is fixed (stays put on horizontal scroll), so push the canvas below it
const headerEl = document.querySelector('header');
function fitHeader(){ wrap.style.marginTop = headerEl.offsetHeight + 'px'; }
fitHeader(); window.addEventListener('resize', fitHeader);
const svg = document.getElementById('edges');
svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
svg.style.height = H+'px';

// legend
const legend = document.getElementById('legend');
order.forEach(b=>{
  const s=document.createElement('span');
  s.innerHTML = `<i style="background:${DATA.colors[b]}"></i>${b}`;
  legend.appendChild(s);
});

// edges
for (const e of DATA.edges) {
  if (!(e.child in xOf) || !(e.parent in xOf)) continue;
  const x1=xOf[e.child], y1=yOf[e.child], x2=xOf[e.parent], y2=yOf[e.parent];
  const p=document.createElementNS('http://www.w3.org/2000/svg','path');
  const my=(y1+y2)/2;
  p.setAttribute('d', `M ${x1} ${y1} C ${x1} ${my}, ${x2} ${my}, ${x2} ${y2}`);
  p.setAttribute('fill','none');
  p.setAttribute('stroke', e.merge ? '#a371f7' : (DATA.colors[DATA.nodes.find(n=>n.id===e.child).branch]||'#888'));
  p.setAttribute('stroke-width', e.merge ? 2.4 : 1.8);
  if (e.merge) p.setAttribute('stroke-dasharray','5 4');
  p.setAttribute('opacity', .8);
  p.dataset.child = e.child; p.dataset.parent = e.parent;
  svg.appendChild(p);
}

// nodes
const host=document.getElementById('nodes');
for (const n of nodes) {
  const d=document.createElement('div');
  d.dataset.id = n.id;
  d.className='node'+(n.tip?' tip':'')+((n.branch==='string-theory'||n.branch==='loop-quantum-gravity')?' draft':'');
  d.style.left=(xOf[n.id]-NODE_W/2)+'px'; d.style.top=yOf[n.id]+'px';
  d.style.borderLeftColor=DATA.colors[n.branch]||'#888';
  const tip = n.tip ? `<span class="tiplabel" style="background:${DATA.colors[n.branch]}22;color:${DATA.colors[n.branch]}">${n.tip}</span>` : '';
  const badges = (n.merge?`<span class="badge merge">⊕ merge</span>`:'')
    + n.badges.map(b=>`<span class="badge ${b.kind}">${b.text}</span>`).join('');
  d.innerHTML =
    `<div class="hd"><span class="yr">${n.year}</span><span class="who">${n.author}</span>`
    + `<span class="tgt">${n.target}.tex</span></div>`
    + `<div class="formula" data-tex="${encodeURIComponent(n.latex)}"></div>`
    + `<div class="regime">${n.regime}</div>`
    + (badges||tip?`<div class="meta">${badges}${tip}</div>`:'');
  host.appendChild(d);
}

function renderMath(){
  document.querySelectorAll('.formula').forEach(el=>{
    const tex=decodeURIComponent(el.getAttribute('data-tex'));
    try { katex.render(tex, el, {throwOnError:false, displayMode:false}); }
    catch(e){ el.textContent = tex; }
  });
}
if (window.katex) renderMath(); else window.addEventListener('load', renderMath);

// drag-to-pan: dragging the background scrolls the canvas; nodes stay interactive
let pan = null, panMoved = false;
wrap.addEventListener('mousedown', ev => {
  if (ev.button !== 0 || ev.target.closest('.node')) return;
  pan = {x: ev.clientX, y: ev.clientY, sx: window.scrollX, sy: window.scrollY};
  panMoved = false; wrap.classList.add('panning'); ev.preventDefault();
});
window.addEventListener('mousemove', ev => {
  if (!pan) return;
  if (Math.abs(ev.clientX-pan.x) + Math.abs(ev.clientY-pan.y) > 3) panMoved = true;
  window.scrollTo(pan.sx - (ev.clientX - pan.x), pan.sy - (ev.clientY - pan.y));
});
window.addEventListener('mouseup', () => { pan = null; wrap.classList.remove('panning'); });

// click a node -> trace its lineage (ancestors + descendants); click background clears
const parentsOf = {}, childrenOf = {};
DATA.nodes.forEach(n => { parentsOf[n.id] = []; childrenOf[n.id] = []; });
DATA.edges.forEach(e => { parentsOf[e.child].push(e.parent); childrenOf[e.parent].push(e.child); });
function reach(id, map) {
  const seen = new Set(), st = [id];
  while (st.length) { const x = st.pop(); for (const y of (map[x]||[])) if (!seen.has(y)) { seen.add(y); st.push(y); } }
  return seen;
}
function highlight(id) {
  const S = new Set([id]);
  reach(id, parentsOf).forEach(x => S.add(x));
  reach(id, childrenOf).forEach(x => S.add(x));
  document.querySelectorAll('.node').forEach(el => el.style.opacity = S.has(el.dataset.id) ? '1' : '0.1');
  svg.querySelectorAll('path').forEach(p =>
    p.setAttribute('opacity', (S.has(p.dataset.child) && S.has(p.dataset.parent)) ? '0.95' : '0.04'));
}
function clearHighlight() {
  document.querySelectorAll('.node').forEach(el => el.style.opacity = '1');
  svg.querySelectorAll('path').forEach(p => p.setAttribute('opacity', '0.8'));
}
document.querySelectorAll('.node').forEach(el =>
  el.addEventListener('click', ev => { ev.stopPropagation(); highlight(el.dataset.id); }));
document.addEventListener('click', () => { if (panMoved) { panMoved = false; return; } clearHighlight(); });

// zoom (uses CSS zoom so the scroll area scales): buttons + ctrl/cmd+wheel
let z = 1;
function setZoom(nz) { z = Math.max(0.12, Math.min(2.2, nz)); wrap.style.zoom = z; }
function fit() {
  const vw = window.innerWidth - 40, vh = window.innerHeight - headerEl.offsetHeight - 40;
  setZoom(Math.min(vw / W, vh / H)); window.scrollTo(0, 0);
}
document.getElementById('zfit').onclick = fit;
document.getElementById('z1').onclick = () => setZoom(1);
document.getElementById('zin').onclick = () => setZoom(z * 1.2);
document.getElementById('zout').onclick = () => setZoom(z / 1.2);
window.addEventListener('wheel', ev => {
  if (ev.ctrlKey || ev.metaKey) { ev.preventDefault(); setZoom(z * (ev.deltaY < 0 ? 1.1 : 0.9)); }
}, {passive: false});
</script>
</body>
</html>
"""


def render_html(model: dict) -> str:
    return _HTML.replace("__DATA__", json.dumps(model))


def generate(contributions_dir, data_file, out_path) -> str:
    reg = load_registry(data_file)
    contributions = load_all(contributions_dir)
    model = build_model(contributions, reg)
    html = render_html(model)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return f"wrote {len(model['nodes'])} nodes, {len(model['edges'])} edges to {out}"


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate the git-physica HTML visualisation.")
    ap.add_argument("--contributions", default="contributions")
    ap.add_argument("--data", default="data/physical_data.yaml")
    ap.add_argument("--out", default="build/git-physica.html")
    args = ap.parse_args()
    print(generate(args.contributions, args.data, args.out))


if __name__ == "__main__":
    main()
