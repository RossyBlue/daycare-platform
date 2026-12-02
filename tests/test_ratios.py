import pytest

from app.domain.ratios import band_for_age, check_ratio, group_band

pytestmark = pytest.mark.req("RF08")


@pytest.mark.parametrize("age,code", [(0, "INFANT"), (11, "INFANT"), (12, "TODDLER1"), (18, "TODDLER1"),
                                       (19, "TODDLER2"), (35, "TODDLER2"), (36, "PRESCH3"),
                                       (48, "PRESCH4"), (70, "PRESCH4")])
def test_band_boundaries(age, code):
    assert band_for_age(age).code == code


def test_infant_ratio_ok_and_violation():
    assert check_ratio([6] * 3, 1).compliant
    r = check_ratio([6] * 4, 1)
    assert not r.compliant and r.required_educators == 2


def test_group_size_limit():
    r = check_ratio([40] * 17, 3)  # 3 años: máx 16
    assert not r.compliant and any("máximo" in a for a in r.alerts)


def test_rest_period_relaxes_ratio():
    assert not check_ratio([40] * 9, 1).compliant           # 1:8 -> requiere 2
    assert check_ratio([40] * 9, 1, resting=True).compliant  # 1:12 -> basta 1


def test_mixed_age_majority_rule():
    ages = [24, 25, 26, 40, 41]  # mayoría 19-36 meses -> 1:6
    assert group_band(ages).code == "TODDLER2"


def test_mixed_age_not_allowed_under_19_months():
    with pytest.raises(ValueError):
        group_band([10, 30, 30])


def test_empty_group_and_negative_age():
    with pytest.raises(ValueError):
        group_band([])
    with pytest.raises(ValueError):
        band_for_age(-1)
