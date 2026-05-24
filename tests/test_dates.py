from build_history import _unix_seconds, _year


def test_year_display_ce():
    assert _year("1687-07-05") == "1687"


def test_year_display_bce():
    assert _year("350 BCE") == "350 BCE"


def test_bce_is_negative():
    assert _unix_seconds("350 BCE") < 0


def test_strictly_increasing_across_bce_ce_boundary():
    # 350 BCE must sort before every CE date, including early-CE ones like 1619.
    assert _unix_seconds("350 BCE") < _unix_seconds("1619-01-01") < _unix_seconds("2000-01-01")


def test_bce_sorts_before_early_ce_regression():
    # regression: the BCE offset must account for the ~1970-year gap to the epoch,
    # otherwise "350 BCE" collapses to ~350 years before 1970 (i.e. ~1620 CE).
    assert _unix_seconds("350 BCE") < _unix_seconds("0001-01-01")
