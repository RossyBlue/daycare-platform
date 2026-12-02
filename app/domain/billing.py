"""RF05: split billing. Regla de redondeo: centavos, ROUND_HALF_UP; el aporte estatal se
calcula por diferencia, de modo que copago + aporte == tarifa del centro SIEMPRE."""
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from .subsidy import parent_fee

CENT = Decimal("0.01")


@dataclass(frozen=True)
class Split:
    tier: str | None
    center_fee: Decimal
    parent_fee: Decimal
    state_contribution: Decimal


def q(x) -> Decimal:
    return Decimal(str(x)).quantize(CENT, rounding=ROUND_HALF_UP)


def split_billing(center_fee, hours, rules: dict | None = None) -> Split:
    """Supuesto declarado: aporte estatal = tarifa del centro - tarifa plana de la familia
    (el monto real del Affordability Grant por edad está pendiente de verificación)."""
    center = q(center_fee)
    if center < 0:
        raise ValueError("La tarifa del centro no puede ser negativa")
    fee = parent_fee(hours, rules)
    if fee.monthly_parent_fee is None:
        return Split(None, center, center, Decimal("0.00"))
    parent = min(q(fee.monthly_parent_fee), center)
    return Split(fee.tier, center, parent, center - parent)
