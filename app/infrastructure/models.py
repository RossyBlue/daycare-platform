"""Modelo relacional en 3FN. Cada columna lleva comentario (alimenta el diccionario de datos)."""
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Time, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def col(desc, *args, **kw):
    return mapped_column(*args, comment=desc, **kw)


def pk():
    return col("Identificador interno", Integer, primary_key=True)


class Guardian(Base):
    __tablename__ = "guardian"
    id: Mapped[int] = pk()
    name: Mapped[str] = col("Nombre completo del tutor", String(120))
    email: Mapped[str | None] = col("Correo de contacto", String(120), nullable=True)


class Room(Base):
    __tablename__ = "room"
    id: Mapped[int] = pk()
    code: Mapped[str] = col("Código único de la sala", String(40), unique=True)
    band_code: Mapped[str] = col("Banda de edad que atiende la sala (ver ratio_rule.band_code)", String(20))


class Child(Base):
    __tablename__ = "child"
    id: Mapped[int] = pk()
    code: Mapped[str] = col("Código único del niño (seudónimo)", String(20), unique=True)
    first_name: Mapped[str] = col("Nombre", String(60))
    last_name: Mapped[str] = col("Apellido", String(60))
    birth_date: Mapped[date] = col("Fecha de nacimiento", Date)
    guardian_id: Mapped[int] = col("Tutor responsable", Integer, ForeignKey("guardian.id"))


class Enrollment(Base):
    __tablename__ = "enrollment"
    id: Mapped[int] = pk()
    child_id: Mapped[int] = col("Niño inscrito", Integer, ForeignKey("child.id"))
    room_id: Mapped[int] = col("Sala asignada", Integer, ForeignKey("room.id"))
    monthly_center_fee: Mapped[Decimal] = col("Tarifa mensual completa del centro (CAD)", Numeric(10, 2))
    start_date: Mapped[date] = col("Inicio de la inscripción", Date)
    end_date: Mapped[date | None] = col("Fin (baja lógica); nulo si está vigente", Date, nullable=True)


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (UniqueConstraint("child_id", "day", name="uq_attendance_child_day"),)
    id: Mapped[int] = pk()
    child_id: Mapped[int] = col("Niño que asistió", Integer, ForeignKey("child.id"))
    room_id: Mapped[int] = col("Sala donde estuvo", Integer, ForeignKey("room.id"))
    day: Mapped[date] = col("Fecha de asistencia", Date)
    check_in: Mapped[time] = col("Hora de entrada", Time)
    check_out: Mapped[time] = col("Hora de salida", Time)


class Educator(Base):
    __tablename__ = "educator"
    id: Mapped[int] = pk()
    code: Mapped[str] = col("Código único del educador", String(20), unique=True)
    name: Mapped[str] = col("Nombre completo", String(120))
    certification: Mapped[str] = col("Nivel de certificación (Level 1-3)", String(20))


class Shift(Base):
    __tablename__ = "shift"
    id: Mapped[int] = pk()
    educator_id: Mapped[int] = col("Educador del turno", Integer, ForeignKey("educator.id"))
    room_id: Mapped[int] = col("Sala cubierta", Integer, ForeignKey("room.id"))
    day: Mapped[date] = col("Fecha del turno", Date)
    start_time: Mapped[time] = col("Inicio del turno", Time)
    end_time: Mapped[time] = col("Fin del turno", Time)


class RatioRule(Base):
    __tablename__ = "ratio_rule"
    id: Mapped[int] = pk()
    band_code: Mapped[str] = col("Código de la banda de edad", String(20))
    min_months: Mapped[int] = col("Edad mínima en meses (incluida)", Integer)
    max_months: Mapped[int | None] = col("Edad máxima en meses (excluida); nulo = sin tope", Integer, nullable=True)
    ratio: Mapped[int] = col("Niños por educador", Integer)
    max_group: Mapped[int] = col("Máximo de niños por grupo", Integer)
    rest_ratio: Mapped[int | None] = col("Niños por educador en descanso", Integer, nullable=True)
    valid_from: Mapped[date] = col("Inicio de vigencia", Date)
    valid_to: Mapped[date | None] = col("Fin de vigencia; nulo = vigente", Date, nullable=True)


class FeeTier(Base):
    __tablename__ = "fee_tier"
    id: Mapped[int] = pk()
    code: Mapped[str] = col("Código del tramo (FULL_TIME, PART_TIME)", String(20))
    min_hours: Mapped[Decimal] = col("Horas mensuales mínimas (incluidas)", Numeric(8, 2))
    max_hours: Mapped[Decimal | None] = col("Horas mensuales máximas (excluidas)", Numeric(8, 2), nullable=True)
    monthly_fee: Mapped[Decimal] = col("Tarifa mensual plana para la familia (CAD)", Numeric(10, 2))
    valid_from: Mapped[date] = col("Inicio de vigencia", Date)
    valid_to: Mapped[date | None] = col("Fin de vigencia; nulo = vigente", Date, nullable=True)


class Invoice(Base):
    __tablename__ = "invoice"
    __table_args__ = (UniqueConstraint("child_id", "period", name="uq_invoice_child_period"),)
    id: Mapped[int] = pk()
    child_id: Mapped[int] = col("Niño facturado", Integer, ForeignKey("child.id"))
    period: Mapped[str] = col("Mes facturado (AAAA-MM)", String(7))
    hours: Mapped[Decimal] = col("Horas del mes (instantánea al cerrar)", Numeric(8, 2))
    tier: Mapped[str | None] = col("Tramo aplicado; nulo si no aplica tarifa plana", String(20), nullable=True)
    center_fee: Mapped[Decimal] = col("Tarifa completa del centro", Numeric(10, 2))
    parent_fee: Mapped[Decimal] = col("Copago de la familia", Numeric(10, 2))
    state_contribution: Mapped[Decimal] = col("Aporte estatal", Numeric(10, 2))


class Payment(Base):
    __tablename__ = "payment"
    id: Mapped[int] = pk()
    invoice_id: Mapped[int] = col("Factura abonada", Integer, ForeignKey("invoice.id"))
    amount: Mapped[Decimal] = col("Monto pagado (CAD)", Numeric(10, 2))
    paid_on: Mapped[date] = col("Fecha de pago", Date)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = pk()
    at: Mapped[datetime] = col("Momento del evento", DateTime)
    username: Mapped[str] = col("Usuario que actuó", String(60))
    role: Mapped[str] = col("Rol con el que actuó", String(20))
    action: Mapped[str] = col("Acción (create, update, delete, billing_run...)", String(40))
    entity: Mapped[str] = col("Entidad afectada", String(40))
    entity_id: Mapped[str | None] = col("Identificador de la entidad", String(40), nullable=True)
    detail: Mapped[str | None] = col("Detalle legible del cambio", String(300), nullable=True)
