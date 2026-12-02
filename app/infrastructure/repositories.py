"""Repositorios: acceso a datos (consultas de lectura) de la capa de infraestructura.
La capa de aplicación orquesta los casos de uso y no escribe consultas SQL directamente."""
from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .models import Attendance, AuditLog, Child, Enrollment, FeeTier, Guardian, Invoice, Payment, RatioRule, Room, Shift


# ---- genéricos ----
def by_code(s: Session, model, code: str):
    return s.scalar(select(model).where(model.code == code))


def exists_by_code(s: Session, model, code: str) -> bool:
    return s.scalar(select(model.id).where(model.code == code)) is not None


def get(s: Session, model, pk: int):
    return s.get(model, pk)


def all_rooms(s: Session):
    return list(s.scalars(select(Room).order_by(Room.code)))


# ---- fichas ----
def _child_q():
    return (select(Child, Guardian, Enrollment, Room).join(Guardian, Child.guardian_id == Guardian.id)
            .join(Enrollment, Enrollment.child_id == Child.id).join(Room, Enrollment.room_id == Room.id))


def child_detail(s: Session, code: str):
    return s.execute(_child_q().where(Child.code == code)).first()


def children_detail(s: Session, active_only: bool = True):
    q = _child_q().order_by(Child.code)
    if active_only:
        q = q.where(Enrollment.end_date.is_(None))
    return s.execute(q).all()


def count_active_children(s: Session, on: date) -> int:
    return s.scalar(select(func.count()).select_from(Enrollment).where(
        Enrollment.start_date <= on, or_(Enrollment.end_date.is_(None), Enrollment.end_date >= on)))


def enrolled_between(s: Session, first: date, last: date):
    return s.execute(select(Enrollment, Child).join(Child, Enrollment.child_id == Child.id)
                     .where(Enrollment.start_date <= last, or_(Enrollment.end_date.is_(None), Enrollment.end_date >= first))
                     .order_by(Child.code)).all()


def enrollment_windows(s: Session):
    return s.execute(select(Enrollment.child_id, Enrollment.start_date, Enrollment.end_date)).all()


# ---- asistencia y turnos ----
def attendance_exists(s: Session, child_id: int, day: date) -> bool:
    return s.scalar(select(Attendance.id).where(Attendance.child_id == child_id, Attendance.day == day)) is not None


def attendance_times(s: Session, first: date, last: date):
    return s.execute(select(Attendance.child_id, Attendance.check_in, Attendance.check_out)
                     .where(Attendance.day >= first, Attendance.day <= last)).all()


def room_attendance_times(s: Session, room_id: int, day: date):
    return s.execute(select(Attendance.check_in, Attendance.check_out)
                     .where(Attendance.room_id == room_id, Attendance.day == day)).all()


def shift_times(s: Session, room_id: int, day: date):
    return s.execute(select(Shift.start_time, Shift.end_time).where(Shift.room_id == room_id, Shift.day == day)).all()


def attendance_for_audit(s: Session, first: date, last: date):
    return s.execute(select(Attendance, Child.code, Room.code).join(Child, Attendance.child_id == Child.id)
                     .join(Room, Attendance.room_id == Room.id)
                     .where(Attendance.day >= first, Attendance.day <= last).order_by(Child.code, Attendance.day)).all()


# ---- reglas con vigencia ----
def active_rules(s: Session, on: date):
    bands = s.scalars(select(RatioRule).where(
        RatioRule.valid_from <= on, or_(RatioRule.valid_to.is_(None), RatioRule.valid_to >= on))
        .order_by(RatioRule.min_months)).all()
    tiers = s.scalars(select(FeeTier).where(
        FeeTier.valid_from <= on, or_(FeeTier.valid_to.is_(None), FeeTier.valid_to >= on))
        .order_by(FeeTier.min_hours.desc())).all()
    return bands, tiers


# ---- facturación ----
def invoice_count(s: Session, period: str) -> int:
    return s.scalar(select(func.count()).select_from(Invoice).where(Invoice.period == period))


def invoices_with_child(s: Session, period: str, child_code: str | None = None):
    q = select(Invoice, Child.code).join(Child, Invoice.child_id == Child.id).where(Invoice.period == period)
    if child_code:
        q = q.where(Child.code == child_code)
    return s.execute(q.order_by(Child.code)).all()


def paid_totals(s: Session) -> dict:
    return dict(s.execute(select(Payment.invoice_id, func.sum(Payment.amount)).group_by(Payment.invoice_id)).all())


def invoice_totals(s: Session, period: str):
    return s.execute(select(func.count(), func.coalesce(func.sum(Invoice.center_fee), 0),
                            func.coalesce(func.sum(Invoice.parent_fee), 0),
                            func.coalesce(func.sum(Invoice.state_contribution), 0))
                     .where(Invoice.period == period)).one()


def invoice_tier_counts(s: Session, period: str) -> dict:
    return dict(s.execute(select(Invoice.tier, func.count()).where(Invoice.period == period).group_by(Invoice.tier)).all())


# ---- auditoría ----
def recent_audit(s: Session, limit: int):
    return s.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)).all()
