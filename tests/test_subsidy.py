from decimal import Decimal

import pytest

from app.domain.subsidy import parent_fee

pytestmark = pytest.mark.req("RF03")


@pytest.mark.parametrize("hours,tier,fee", [
    (100, "FULL_TIME", "326.25"), (180, "FULL_TIME", "326.25"),
    (99.5, "PART_TIME", "230.00"), (50, "PART_TIME", "230.00"),
])
def test_tiers(hours, tier, fee):
    r = parent_fee(hours)
    assert r.tier == tier and r.monthly_parent_fee == Decimal(fee)


def test_below_threshold_has_no_flat_fee():
    r = parent_fee(49.99)
    assert r.tier is None and r.monthly_parent_fee is None


def test_negative_hours():
    with pytest.raises(ValueError):
        parent_fee(-1)
