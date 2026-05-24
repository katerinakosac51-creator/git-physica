from verify.record import ReducesTo
from verify.limits import check_limit

def test_series_sr_energy_reduces_to_classical():
    # E = m c^2 / sqrt(1 - v^2/c^2); expand in v -> m c^2 + m v^2 / 2
    rt = ReducesTo(
        target="newton-energy",
        method="series",
        params={"expr": "m*c**2/sqrt(1 - v**2/c**2)",
                "var": "v", "point": 0, "order": 3},
        expect="m*c**2 + m*v**2/2",
    )
    res = check_limit(rt)
    assert res.passed, res.detail

def test_subs_recovers_target():
    rt = ReducesTo(target="alpha-square", method="subs",
                   params={"expr": "l*w", "subs": {"l": "s", "w": "s"}},
                   expect="s**2")
    res = check_limit(rt)
    assert res.passed, res.detail

def test_limit_mismatch_fails():
    rt = ReducesTo(target="x", method="series",
                   params={"expr": "m*c**2/sqrt(1 - v**2/c**2)",
                           "var": "v", "point": 0, "order": 3},
                   expect="m*v**2")  # wrong
    res = check_limit(rt)
    assert not res.passed
