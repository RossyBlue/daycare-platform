"""Casos de uso. Orquestan reglas del dominio y repositorios (SQLAlchemy)."""
import calendar
import copy
from datetime import date, datetime, time
from decimal import Decimal

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.domain.attendance import age_in_months, stay_hours  # noqa: F401
from app.domain.billing import split_billing
from app.domain.ratios import band_by_code, check_group
from app.domain.rules_loader import load_rules
from app.domain.subsidy import parent_fee
from app.infrastructure import repositories as repo
from app.infrastructure.models import (
    Attendance,
    AuditLog,
    Child,
    Educator,
    Enrollment,
    Guardian,
    Invoice,
    Payment,
    Room,
    Shift,
)

from .errors import ConflictError, InvalidDataError, NotFoundError
from .export_schemas import AttendanceRow, BillingRow, PreAuditError, PreAuditReport


# ---------- utilidades ----------
def month_bounds(period: str) -> tuple[date, date]:
    try:
        y, m = map(int, period.split("-"))
        return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])
    except Exception as e:
        raise InvalidDataError("Periodo inválido, use AAAA-MM") from e


def audit(s: Session, actor, action: str, entity: str, entity_id=None, detail: str = "") -> None:
    s.add(AuditLog(at=datetime.now(), username=actor.user, role=actor.role, action=action,
                   entity=entity, entity_id=str(entity_id) if entity_id is not None else None,
                   detail=detail[:300]))


def _by_code(s: Session, model, code: str, what: str):
    obj = repo.by_code(s, model, code)
    if not obj:
        raise NotFoundError(f"{what} '{code}' no existe")
    return obj


def _room(s: Session, code: str) -> Room:
    return _by_code(s, Room, code, "Sala")


# ---------- RF04: reglas con vigencia ----------
def get_rules(s: Session, on: date) -> dict:
    rules = copy.deepcopy(load_rules())
    bands, tiers = repo.active_rules(s, on)
    if bands:
        rules["ratios"]["bands"] = sorted(
            [{"code": b.band_code, "min_months": b.min_months, "max_months": b.max_months, "ratio": b.ratio,
              "max_group": b.max_group, "rest_ratio": b.rest_ratio} for b in bands],
            key=lambda x: x["min_months"])
    if tiers:
        rules["parent_fees"]["tiers"] = [
            {"code": t.code, "min_hours_month": t.min_hours, "max_hours_month": t.max_hours,
             "monthly_fee": str(t.monthly_fee)} for t in tiers]
    return rules


# ---------- RF01: fichas ----------
def _child_dict(c: Child, g: Guardian, e: Enrollment, r: Room) -> dict:
    return {"code": c.code, "first_name": c.first_name, "last_name": c.last_name,
            "birth_date": c.birth_date, "guardian_name": g.name, "guardian_email": g.email,
            "room_code": r.code, "monthly_center_fee": e.monthly_center_fee,
            "start_date": e.start_date, "end_date": e.end_date}


def _child_row(s: Session, code: str):
    row = repo.child_detail(s, code)
    if not row:
        raise NotFoundError(f"Niño '{code}' no existe")
    return row


def create_child(s: Session, d: dict, actor) -> dict:
    if repo.exists_by_code(s, Child, d["code"]):
        raise ConflictError(f"El niño '{d['code']}' ya existe")
    room = _room(s, d["room_code"])
    g = Guardian(name=d["guardian_name"], email=d.get("guardian_email"))
    s.add(g)
    s.flush()
    c = Child(code=d["code"], first_name=d["first_name"], last_name=d["last_name"],
              birth_date=d["birth_date"], guardian_id=g.id)
    s.add(c)
    s.flush()
    e = Enrollment(child_id=c.id, room_id=room.id, monthly_center_fee=d["monthly_center_fee"],
                   start_date=d["start_date"])
    s.add(e)
    audit(s, actor, "create", "child", c.code, f"sala {room.code}")
    s.commit()
    return _child_dict(c, g, e, room)


def list_children(s: Session, active_only: bool = True) -> list[dict]:
    return [_child_dict(*r) for r in repo.children_detail(s, active_only)]


def update_child(s: Session, code: str, d: dict, actor) -> dict:
    c, g, e, r = _child_row(s, code)
    for f in ("first_name", "last_name"):
        if d.get(f) is not None:
            setattr(c, f, d[f])
    if d.get("monthly_center_fee") is not None:
        e.monthly_center_fee = d["monthly_center_fee"]
    if d.get("room_code"):
        r = _room(s, d["room_code"])
        e.room_id = r.id
    audit(s, actor, "update", "child", code, ",".join(k for k, v in d.items() if v is not None))
    s.commit()
    return _child_dict(c, g, e, r)


def deactivate_child(s: Session, code: str, end: date, actor) -> dict:
    c, g, e, r = _child_row(s, code)
    e.end_date = end
    audit(s, actor, "delete", "child", code, f"baja {end}")
    s.commit()
    return _child_dict(c, g, e, r)


# ---------- RF02: asistencia ----------
def record_attendance(s: Session, records: list[dict], actor) -> list[dict]:
    out = []
    try:
        for r in records:
            child = _by_code(s, Child, r["child_code"], "Niño")
            room = _room(s, r["room_code"])
            hours = stay_hours(r["check_in"], r["check_out"])  # ValueError si salida <= entrada
            if repo.attendance_exists(s, child.id, r["day"]):
                raise ConflictError(f"Ya existe asistencia de {child.code} el {r['day']}")
            s.add(Attendance(child_id=child.id, room_id=room.id, day=r["day"],
                             check_in=r["check_in"], check_out=r["check_out"]))
            s.flush()
            out.append({"child_code": child.code, "day": r["day"], "hours": hours})
        audit(s, actor, "create", "attendance", None, f"{len(out)} registros")
        s.commit()
    except ValueError as e:
        s.rollback()
        raise InvalidDataError(str(e)) from e
    except Exception:
        s.rollback()
        raise
    return out


def month_hours(s: Session, first: date, last: date) -> dict[int, Decimal]:
    rows = repo.attendance_times(s, first, last)
    totals: dict[int, Decimal] = {}
    for cid, cin, cout in rows:
        try:
            totals[cid] = totals.get(cid, Decimal(0)) + stay_hours(cin, cout)
        except ValueError:
            continue  # registro inválido: lo detecta la pre-auditoría (RF10)
    return totals


# ---------- RF03: elegibilidad ----------
def eligibility(s: Session, child_code: str, period: str) -> dict:
    first, last = month_bounds(period)
    child = _by_code(s, Child, child_code, "Niño")
    hours = month_hours(s, first, last).get(child.id, Decimal(0))
    fee = parent_fee(hours, get_rules(s, first))
    return {"child_code": child_code, "period": period, "hours": hours, "tier": fee.tier,
            "monthly_parent_fee": fee.monthly_parent_fee, "note": fee.note}


# ---------- RF07 ----------
def create_educator(s: Session, d: dict, actor) -> dict:
    if repo.exists_by_code(s, Educator, d["code"]):
        raise ConflictError(f"El educador '{d['code']}' ya existe")
    e = Educator(code=d["code"], name=d["name"], certification=d["certification"])
    s.add(e)
    audit(s, actor, "create", "educator", d["code"])
    s.commit()
    return {"code": e.code, "name": e.name, "certification": e.certification}


def create_shift(s: Session, d: dict, actor) -> dict:
    e = _by_code(s, Educator, d["educator_code"], "Educador")
    r = _room(s, d["room_code"])
    if d["end_time"] <= d["start_time"]:
        raise InvalidDataError("El fin del turno debe ser posterior al inicio")
    s.add(Shift(educator_id=e.id, room_id=r.id, day=d["day"], start_time=d["start_time"], end_time=d["end_time"]))
    audit(s, actor, "create", "shift", e.code, f"{r.code} {d['day']}")
    s.commit()
    return {**d}


def staff_hours(s: Session, room_code: str, day: date) -> dict:
    r = _room(s, room_code)
    shifts = repo.shift_times(s, r.id, day)
    mins = sum((b.hour * 60 + b.minute) - (a.hour * 60 + a.minute) for a, b in shifts)
    return {"room_code": room_code, "day": day, "educators": len(shifts), "staff_hours": round(mins / 60, 2)}


# ---------- RF08: ratios ----------
def _slots(start=time(7, 0), end=time(18, 0), step=30):
    t = start.hour * 60 + start.minute
    while t < end.hour * 60 + end.minute:
        yield time(t // 60, t % 60)
        t += step


def ratio_day(s: Session, room_code: str, day: date, resting: bool = False, only_violations: bool = False) -> list[dict]:
    room = _room(s, room_code)
    band = band_by_code(room.band_code, get_rules(s, day))
    att = repo.room_attendance_times(s, room.id, day)
    shifts = repo.shift_times(s, room.id, day)
    res = []
    for t in _slots():
        n = sum(1 for a, b in att if a <= t < b)
        e = sum(1 for a, b in shifts if a <= t < b)
        r = check_group(band, n, e, resting)
        if only_violations and r.compliant:
            continue
        res.append({"time": t.strftime("%H:%M"), "children": n, "educators": e,
                    "required_educators": r.required_educators, "compliant": r.compliant,
                    "alerts": list(r.alerts)})
    return res


# ---------- RF05 / RF06: facturación ----------
def run_billing(s: Session, period: str, actor, fail_hook=None) -> dict:
    first, last = month_bounds(period)
    if repo.invoice_count(s, period):
        raise ConflictError(f"El periodo {period} ya fue facturado")
    rules = get_rules(s, first)
    hours = month_hours(s, first, last)
    enrolled = repo.enrolled_between(s, first, last)
    try:
        n, parent_total, state_total = 0, Decimal(0), Decimal(0)
        for enr, child in enrolled:
            h = hours.get(child.id, Decimal(0))
            sp = split_billing(enr.monthly_center_fee, h, rules)
            s.add(Invoice(child_id=child.id, period=period, hours=h, tier=sp.tier, center_fee=sp.center_fee,
                          parent_fee=sp.parent_fee, state_contribution=sp.state_contribution))
            s.flush()
            if fail_hook:
                fail_hook(child.code)
            n += 1
            parent_total += sp.parent_fee
            state_total += sp.state_contribution
        audit(s, actor, "billing_run", "invoice", period, f"{n} facturas")
        s.commit()
    except Exception:
        s.rollback()
        raise
    return {"period": period, "invoices": n, "parent_total": parent_total, "state_total": state_total}


def list_invoices(s: Session, period: str, child_code: str | None = None) -> list[dict]:
    paid = repo.paid_totals(s)
    out = []
    for inv, code in repo.invoices_with_child(s, period, child_code):
        p = Decimal(str(paid.get(inv.id, 0)))
        out.append({"id": inv.id, "child_code": code, "period": inv.period, "hours": inv.hours, "tier": inv.tier,
                    "center_fee": inv.center_fee, "parent_fee": inv.parent_fee,
                    "state_contribution": inv.state_contribution, "paid": p, "balance": inv.parent_fee - p})
    return out


def register_payment(s: Session, invoice_id: int, amount: Decimal, paid_on: date, actor) -> dict:
    inv = repo.get(s, Invoice, invoice_id)
    if not inv:
        raise NotFoundError(f"Factura {invoice_id} no existe")
    s.add(Payment(invoice_id=invoice_id, amount=amount, paid_on=paid_on))
    audit(s, actor, "create", "payment", invoice_id, f"{amount}")
    s.commit()
    child_code = repo.get(s, Child, inv.child_id).code
    return list_invoices(s, inv.period, child_code)[0]


# ---------- RF09 / RF10: exportación y pre-auditoría ----------
def _err_from_validation(record: str, e: ValidationError) -> list[PreAuditError]:
    return [PreAuditError(record=record, field=".".join(map(str, x["loc"])) or None, cause=x["msg"])
            for x in e.errors()]


def preaudit(s: Session, kind: str, period: str) -> tuple[list, PreAuditReport]:
    first, last = month_bounds(period)
    rows, errors, total = [], [], 0
    if kind == "attendance":
        enr = repo.enrollment_windows(s)
        for a, ccode, rcode in repo.attendance_for_audit(s, first, last):
            total += 1
            rec = f"{ccode}@{a.day}"
            if not any(c == a.child_id and st <= a.day and (en is None or en >= a.day) for c, st, en in enr):
                errors.append(PreAuditError(record=rec, field="child_code", cause="Sin inscripción vigente en esa fecha"))
                continue
            try:
                h = stay_hours(a.check_in, a.check_out)
            except ValueError as e:
                errors.append(PreAuditError(record=rec, field="check_out", cause=str(e)))
                continue
            try:
                rows.append(AttendanceRow(child_code=ccode, room_code=rcode, day=a.day,
                                          check_in=a.check_in.strftime("%H:%M"),
                                          check_out=a.check_out.strftime("%H:%M"), hours=h))
            except ValidationError as e:
                errors.extend(_err_from_validation(rec, e))
    elif kind == "billing":
        for inv, ccode in repo.invoices_with_child(s, period):
            total += 1
            try:
                rows.append(BillingRow(child_code=ccode, period=inv.period, hours=inv.hours, center_fee=inv.center_fee,
                                       parent_fee=inv.parent_fee, state_contribution=inv.state_contribution))
            except ValidationError as e:
                errors.extend(_err_from_validation(f"{ccode}@{period}", e))
    else:
        raise InvalidDataError("Tipo de exportación no soportado (attendance | billing)")
    bad = len({e.record for e in errors})
    return rows, PreAuditReport(kind=kind, period=period, total=total, valid=total - bad, ok=not errors, errors=errors)


# ---------- RF12: consulta de bitácora ----------
def list_audit(s: Session, limit: int = 50) -> list[dict]:
    return [{"at": r.at, "user": r.username, "role": r.role, "action": r.action, "entity": r.entity,
             "entity_id": r.entity_id, "detail": r.detail} for r in repo.recent_audit(s, limit)]


# ---------- RF11: tablero de resumen ----------
def dashboard(s: Session, period: str, day: date | None = None) -> dict:
    """Resumen mensual: niños, asistencia, facturación y ratios por sala en un día."""
    first, last = month_bounds(period)
    day = day or last
    hours = month_hours(s, first, last)
    n_att = len(repo.attendance_times(s, first, last))
    n_inv, center, parent, state = repo.invoice_totals(s, period)
    rooms = []
    for room in repo.all_rooms(s):
        slots = ratio_day(s, room.code, day)
        bad = [x for x in slots if not x["compliant"]]
        rooms.append({"room_code": room.code, "slots": len(slots), "violations": len(bad),
                      "worst_shortage": max((x["required_educators"] - x["educators"] for x in bad), default=0)})
    return {"period": period, "day": day, "active_children": repo.count_active_children(s, last),
            "attendance": {"records": n_att, "children": len(hours), "hours": sum(hours.values(), Decimal(0))},
            "billing": {"invoiced": n_inv > 0, "invoices": n_inv, "center_total": Decimal(str(center)),
                        "parent_total": Decimal(str(parent)), "state_total": Decimal(str(state)),
                        "tiers": {str(k): v for k, v in repo.invoice_tier_counts(s, period).items()}},
            "ratios": rooms}
