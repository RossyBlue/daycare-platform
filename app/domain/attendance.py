"""RF02: horas de permanencia."""
from datetime import time
from decimal import ROUND_HALF_UP, Decimal


def stay_hours(check_in: time, check_out: time) -> Decimal:
    minutes = (check_out.hour * 60 + check_out.minute) - (check_in.hour * 60 + check_in.minute)
    if minutes <= 0:
        raise ValueError("La salida debe ser posterior a la entrada")
    return (Decimal(minutes) / 60).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def age_in_months(born, ref) -> int:
    return (ref.year - born.year) * 12 + ref.month - born.month - (1 if ref.day < born.day else 0)
