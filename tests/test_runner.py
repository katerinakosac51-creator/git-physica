from verify.record import Contribution, Author, Citation, Formula, Prediction
from verify.registry import load_registry
from verify.runner import verify_record

REG = load_registry("data/physical_data.yaml")

def _contrib(**over):
    base = dict(
        id="kepler", seq=30,
        author=Author("Kepler", "k@e"), date="1619-01-01",
        citation=Citation("Kepler 1619", None, None),
        target="gravitation",
        formula=Formula("T^2=...", "4*pi**2*a**3/(G*M)", "T^2",
                        ["pi", "a", "G", "M"]),
        supersedes=[], reduces_to=None, regime="solar system",
        predictions=[Prediction(
            "earth_period", "sqrt(4*pi**2*earth_a**3/GM_sun)",
            "earth_period", "pass")],
        narrative="third law",
    )
    base.update(over)
    return Contribution(**base)

def test_all_checks_pass():
    res = verify_record(_contrib(), REG)
    assert res.ok, res.summary()
    assert any(r.name == "dimensions" for r in res.checks)
    assert any(r.name.startswith("prediction:") for r in res.checks)

def test_bad_dimensions_makes_record_fail():
    res = verify_record(_contrib(
        formula=Formula("x", "4*pi**2*a**3/(G*M)", "M", ["pi","a","G","M"])),
        REG)
    assert not res.ok
