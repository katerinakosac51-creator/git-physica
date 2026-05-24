from verify.record import Prediction
from verify.registry import load_registry
from verify.predictions import check_prediction

REG = load_registry("data/physical_data.yaml")

def test_kepler_earth_period_passes():
    # sqrt(4 pi^2 a^3 / GM) compared to observed earth_period
    p = Prediction(
        name="earth_period",
        compute="sqrt(4*pi**2*earth_a**3/GM_sun)",
        observation="earth_period", status="pass")
    res = check_prediction(p, REG)
    assert res.passed, res.detail

def test_gr_light_deflection_passes():
    p = Prediction(
        name="light_deflection",
        compute="4*GM_sun/(c**2*R_sun)*arcsec_per_rad",
        observation="light_deflection_arcsec", status="pass")
    res = check_prediction(p, REG)
    assert res.passed, res.detail

def test_newton_mercury_known_gap():
    # Newton predicts 0 anomalous precession; observed 43 -> gap of 43 expected
    p = Prediction(
        name="mercury_anomalous_precession",
        compute="0",
        observation="mercury_anomalous_precession_arcsec_century",
        status="known_gap", gap=43.0)
    res = check_prediction(p, REG)
    assert res.passed, res.detail

def test_einstein_mercury_closes_gap():
    p = Prediction(
        name="mercury_anomalous_precession",
        compute=("6*pi*GM_sun/(c**2*mercury_a*(1-mercury_e**2))"
                 "*mercury_orbits_per_century*arcsec_per_rad"),
        observation="mercury_anomalous_precession_arcsec_century",
        status="pass")
    res = check_prediction(p, REG)
    assert res.passed, res.detail

def test_wrong_pass_prediction_fails():
    p = Prediction(name="earth_period", compute="1.0",
                   observation="earth_period", status="pass")
    res = check_prediction(p, REG)
    assert not res.passed
