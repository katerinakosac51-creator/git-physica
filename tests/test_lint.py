import lint

DATA = "data/physical_data.yaml"


def _rec(rid, seq, parents=None, branch=None, sym=None, obs=None):
    p = f"parents: {parents}\n" if parents else ""
    b = f"branch: {branch}\n" if branch else ""
    symbols = sym or []
    preds = ""
    if obs:
        preds = (f"predictions:\n  - name: p\n    compute: \"1\"\n"
                 f"    observation: {obs}\n    status: pass\n")
    else:
        preds = "predictions: []\n"
    return (
        f"id: {rid}\nseq: {seq}\n"
        "author: { name: N, email: n@e }\n"
        'date: "0001-01-01"\n'
        "citation: { reference: r, doi: null, url: null }\n"
        "target: t\n"
        f'formula: {{ latex: x, sympy: "1", dimensions: "1", symbols: {symbols} }}\n'
        "supersedes: []\nreduces_to: null\nregime: all\n" + b + p + preds +
        "narrative: n\n"
    )


def test_real_dataset_is_clean():
    assert lint.lint("contributions", DATA) == []


def test_detects_dangling_parent(tmp_path):
    (tmp_path / "a.yaml").write_text(_rec("root", 10))
    (tmp_path / "b.yaml").write_text(_rec("child", 20, parents=["ghost"]))
    errs = lint.lint(str(tmp_path), DATA)
    assert any("ghost" in e for e in errs)


def test_detects_parent_out_of_order(tmp_path):
    (tmp_path / "a.yaml").write_text(_rec("root", 10))
    (tmp_path / "b.yaml").write_text(_rec("late", 30))
    (tmp_path / "c.yaml").write_text(_rec("early", 20, parents=["late"]))
    errs = lint.lint(str(tmp_path), DATA)
    assert any("must precede" in e for e in errs)


def test_detects_duplicate_seq(tmp_path):
    (tmp_path / "a.yaml").write_text(_rec("x", 10))
    (tmp_path / "b.yaml").write_text(_rec("y", 10))
    errs = lint.lint(str(tmp_path), DATA)
    assert any("duplicate seq" in e for e in errs)


def test_detects_unknown_observation(tmp_path):
    (tmp_path / "a.yaml").write_text(_rec("root", 10, obs="no_such_observation"))
    errs = lint.lint(str(tmp_path), DATA)
    assert any("unknown observation" in e for e in errs)


def test_detects_unknown_symbol(tmp_path):
    (tmp_path / "a.yaml").write_text(_rec("root", 10, sym=["zzz"]))
    errs = lint.lint(str(tmp_path), DATA)
    assert any("no dimension in the registry" in e for e in errs)
