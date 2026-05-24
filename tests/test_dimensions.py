from verify.record import Formula
from verify.registry import load_registry
from verify.dimensions import check_dimensions

REG = load_registry("data/physical_data.yaml")

def test_gravitation_is_a_force():
    f = Formula(latex="", sympy="G*m1*m2/r**2",
                dimensions="M L T^-2", symbols=["G", "m1", "m2", "r"])
    res = check_dimensions(f, REG)
    assert res.passed, res.detail

def test_dimension_mismatch_fails():
    f = Formula(latex="", sympy="G*m1*m2/r**2",
                dimensions="M", symbols=["G", "m1", "m2", "r"])
    res = check_dimensions(f, REG)
    assert not res.passed

def test_kepler_third_law_dimensionally_balanced():
    # T**2 has dim T^2; 4*pi**2*a**3/(G*M) -> L^3 / (L^3 M^-1 T^-2 * M) = T^2
    f = Formula(latex="", sympy="4*pi**2*a**3/(G*M)",
                dimensions="T^2", symbols=["pi", "a", "G", "M"])
    res = check_dimensions(f, REG)
    assert res.passed, res.detail
