"""Tarifa plana de Alberta (RF03, base de RF05). Usa Decimal, nunca float."""
from dataclasses import dataclass
from decimal import Decimal

from .rules_loader import load_rules


@dataclass(frozen=True)
class FeeResult:
    tier: str | None
    monthly_parent_fee: Decimal | None
    hours: Decimal
    note: str


def parent_fee(hours_in_month: Decimal | float, rules: dict | None = None) -> FeeResult:
    rules = rules or load_rules()
    hours = Decimal(str(hours_in_month))
    if hours < 0:
        raise ValueError("Las horas no pueden ser negativas")
    for t in sorted(rules["parent_fees"]["tiers"], key=lambda x: -x["min_hours_month"]):
        if hours >= t["min_hours_month"]:
            return FeeResult(t["code"], Decimal(t["monthly_fee"]), hours, "Tarifa plana aplicable")
    return FeeResult(None, None, hours, rules["parent_fees"]["below_min_hours"])
