"""RF08: ratios educador/niño y tamaño de grupo (Alberta). Funciones puras."""
from dataclasses import dataclass
from math import ceil

from .rules_loader import load_rules


@dataclass(frozen=True)
class AgeBand:
    code: str
    min_months: int
    max_months: int | None
    ratio: int
    max_group: int
    rest_ratio: int | None


@dataclass(frozen=True)
class RatioResult:
    band: str
    ratio: int
    max_group: int
    children: int
    required_educators: int
    educators: int
    compliant: bool
    alerts: tuple[str, ...]


def _bands(rules: dict | None = None) -> list[AgeBand]:
    rules = rules or load_rules()
    return [
        AgeBand(b["code"], b["min_months"], b["max_months"], b["ratio"], b["max_group"], b["rest_ratio"])
        for b in rules["ratios"]["bands"]
    ]


def band_by_code(code: str, rules: dict | None = None) -> AgeBand:
    for b in _bands(rules):
        if b.code == code:
            return b
    raise ValueError(f"Banda de edad desconocida: {code}")


def band_for_age(age_months: int, rules: dict | None = None) -> AgeBand:
    if age_months < 0:
        raise ValueError("La edad no puede ser negativa")
    for b in _bands(rules):
        if age_months >= b.min_months and (b.max_months is None or age_months < b.max_months):
            return b
    raise ValueError(f"Sin banda para {age_months} meses")


def group_band(ages_months: list[int], rules: dict | None = None) -> AgeBand:
    """Banda de un grupo. Mixto solo si todos tienen >= 19 meses; rige la mayoría
    (en empate, la banda más joven, que es la más estricta)."""
    if not ages_months:
        raise ValueError("El grupo no tiene niños")
    rules = rules or load_rules()
    bands = [band_for_age(a, rules) for a in ages_months]
    codes = {b.code for b in bands}
    if len(codes) > 1 and min(ages_months) < rules["ratios"]["mixed_age_min_months"]:
        raise ValueError("Grupo mixto no permitido con niños menores de 19 meses")
    counts: dict[str, int] = {}
    for b in bands:
        counts[b.code] = counts.get(b.code, 0) + 1
    order = [b.code for b in _bands(rules)]
    winner = min(counts, key=lambda c: (-counts[c], order.index(c)))
    return next(b for b in bands if b.code == winner)


def required_educators(children: int, ratio: int) -> int:
    return ceil(children / ratio) if children > 0 else 0


def check_group(band: AgeBand, children: int, educators: int, resting: bool = False) -> RatioResult:
    ratio = band.rest_ratio if (resting and band.rest_ratio) else band.ratio
    need = required_educators(children, ratio)
    alerts = []
    if educators < need:
        alerts.append(f"Faltan {need - educators} educador(es): ratio 1:{ratio}")
    if children > band.max_group:
        alerts.append(f"Grupo de {children} excede el máximo de {band.max_group}")
    return RatioResult(band.code, ratio, band.max_group, children, need, educators, not alerts, tuple(alerts))


def check_ratio(ages_months: list[int], educators: int, resting: bool = False,
                rules: dict | None = None) -> RatioResult:
    band = group_band(ages_months, rules)
    return check_group(band, len(ages_months), educators, resting)
