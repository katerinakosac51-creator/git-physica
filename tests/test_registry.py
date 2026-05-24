from verify.registry import load_registry, parse_dimension
from sympy.physics.units.systems.si import dimsys_SI
from sympy.physics.units import length, time

def test_loads_three_registries():
    reg = load_registry("data/physical_data.yaml")
    assert reg.symbol_dims["G"] == "L^3 M^-1 T^-2"
    assert reg.constants["c"] == 2.998e8
    assert reg.observations["light_deflection_arcsec"].value == 1.75
    assert reg.observations["light_deflection_arcsec"].tolerance == 0.05

def test_parse_dimension_velocity():
    dim = parse_dimension("L T^-1")
    deps = dimsys_SI.get_dimensional_dependencies(dim)
    assert deps == dimsys_SI.get_dimensional_dependencies(length / time)

def test_parse_dimensionless():
    dim = parse_dimension("1")
    assert dimsys_SI.get_dimensional_dependencies(dim) == {}

def test_parse_dimension_current_charge():
    # electric charge = current * time
    from sympy.physics.units import current, time as _time
    got = dimsys_SI.get_dimensional_dependencies(parse_dimension("I T"))
    want = dimsys_SI.get_dimensional_dependencies(current * _time)
    assert got == want

def test_parse_dimension_coulomb_constant():
    # k_e has dimension M L^3 T^-4 I^-2; k_e * q^2 / r^2 must be a force
    from sympy.physics.units import current
    ke = parse_dimension("M L^3 T^-4 I^-2")
    q = parse_dimension("I T")
    r = parse_dimension("L")
    force = ke * q * q / r**2
    got = dimsys_SI.get_dimensional_dependencies(force)
    want = dimsys_SI.get_dimensional_dependencies(parse_dimension("M L T^-2"))
    assert got == want
