from build_history import _unix_seconds, _year


def test_year_display_ce():
    assert _year("1687-07-05") == "1687"


def test_year_display_bce():
    assert _year("350 BCE") == "350 BCE"


def test_bce_is_negative():
    assert _unix_seconds("350 BCE") < 0


def test_strictly_increasing_across_bce_ce_boundary():
    assert _unix_seconds("350 BCE") < _unix_seconds("1687-07-05") < _unix_seconds("2000-01-01")
