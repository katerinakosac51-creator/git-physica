import json
import re
from visualize import build_model, render_html
from verify.record import load_all
from verify.registry import load_registry

DATA = "data/physical_data.yaml"
CONTRIB = "contributions"


def _model():
    return build_model(load_all(CONTRIB), load_registry(DATA))


def test_model_has_a_node_per_record():
    contribs = load_all(CONTRIB)
    m = _model()
    assert len(m["nodes"]) == len(contribs)
    ids = {n["id"] for n in m["nodes"]}
    assert {"maxwell-1865", "ligo-2015", "standard-model-1975"} <= ids


def test_unifications_are_marked_as_merges():
    merges = {n["id"] for n in _model()["nodes"] if n["merge"]}
    assert {"maxwell-1865", "einstein-1905-sr-energy",
            "standard-model-1975"} <= merges


def test_every_edge_references_real_nodes():
    m = _model()
    ids = {n["id"] for n in m["nodes"]}
    for e in m["edges"]:
        assert e["child"] in ids and e["parent"] in ids


def test_unmerged_tips_are_labelled():
    labels = {n["id"]: n["tip"] for n in _model()["nodes"] if n["tip"]}
    assert "GRAVITY" in labels.get("ligo-2015", "")
    assert "STANDARD MODEL" in labels.get("standard-model-1975", "")


def test_render_embeds_data_and_loads_katex():
    html = render_html(_model())
    assert "katex.min.js" in html
    blob = re.search(r'<script id="data"[^>]*>(.*?)</script>', html, re.S).group(1)
    assert json.loads(blob)["nodes"]


def test_dot_renders_all_nodes_with_merge_diamonds():
    from visualize_dot import render_dot
    m = _model()
    dot = render_dot(m)
    assert dot.startswith("digraph")
    for n in m["nodes"]:
        assert f'"{n["id"]}"' in dot
    assert "diamond" in dot          # unifications drawn as diamonds
    assert "peripheries=2" in dot    # unmerged tips highlighted
