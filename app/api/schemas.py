from decimal import Decimal

from pydantic import BaseModel, Field


class RatioRequest(BaseModel):
    ages_months: list[int] = Field(min_length=1, description="Edad en meses de cada niño del grupo")
    educators: int = Field(ge=0)
    resting: bool = False


class RatioResponse(BaseModel):
    band: str
    ratio: int
    max_group: int
    children: int
    required_educators: int
    educators: int
    compliant: bool
    alerts: list[str]


class FeeResponse(BaseModel):
    tier: str | None
    monthly_parent_fee: Decimal | None
    hours: Decimal
    note: str


# ---------- operaciones ----------
import datetime as dt


class ChildIn(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    first_name: str = Field(min_length=1, max_length=60)
    last_name: str = Field(min_length=1, max_length=60)
    birth_date: dt.date
    guardian_name: str = Field(min_length=1, max_length=120)
    guardian_email: str | None = None
    room_code: str
    monthly_center_fee: Decimal = Field(ge=0)
    start_date: dt.date


class ChildPatch(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    room_code: str | None = None
    monthly_center_fee: Decimal | None = Field(default=None, ge=0)


class ChildOut(BaseModel):
    code: str
    first_name: str
    last_name: str
    birth_date: dt.date
    guardian_name: str
    guardian_email: str | None
    room_code: str
    monthly_center_fee: Decimal
    start_date: dt.date
    end_date: dt.date | None


class AttendanceIn(BaseModel):
    child_code: str
    room_code: str
    day: dt.date
    check_in: dt.time
    check_out: dt.time


class AttendanceBatch(BaseModel):
    records: list[AttendanceIn] = Field(min_length=1)


class EducatorIn(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=120)
    certification: str


class ShiftIn(BaseModel):
    educator_code: str
    room_code: str
    day: dt.date
    start_time: dt.time
    end_time: dt.time


class BillingRunIn(BaseModel):
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")


class PaymentIn(BaseModel):
    invoice_id: int
    amount: Decimal = Field(gt=0)
    paid_on: dt.date
