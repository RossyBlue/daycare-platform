"""Esquemas Pydantic versionados de las salidas (RF09/RF10, RNF06)."""
import datetime as dt
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator

HHMM = r"^([01]\d|2[0-3]):[0-5]\d$"


class AttendanceRow(BaseModel):
    schema_version: Literal["attendance.v1"] = "attendance.v1"
    child_code: str = Field(min_length=1)
    room_code: str = Field(min_length=1)
    day: dt.date
    check_in: str = Field(pattern=HHMM)
    check_out: str = Field(pattern=HHMM)
    hours: Decimal = Field(gt=0, le=14, decimal_places=2)

    @model_validator(mode="after")
    def out_after_in(self):
        if self.check_out <= self.check_in:
            raise ValueError("La salida debe ser posterior a la entrada")
        return self


class BillingRow(BaseModel):
    schema_version: Literal["billing.v1"] = "billing.v1"
    child_code: str = Field(min_length=1)
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    hours: Decimal = Field(ge=0, decimal_places=2)
    center_fee: Decimal = Field(ge=0, decimal_places=2)
    parent_fee: Decimal = Field(ge=0, decimal_places=2)
    state_contribution: Decimal = Field(ge=0, decimal_places=2)

    @model_validator(mode="after")
    def sums_match(self):
        if self.parent_fee + self.state_contribution != self.center_fee:
            raise ValueError("Copago + aporte estatal debe ser igual a la tarifa del centro")
        return self


class PreAuditError(BaseModel):
    record: str
    field: str | None = None
    cause: str


class PreAuditReport(BaseModel):
    kind: str
    period: str
    total: int
    valid: int
    ok: bool
    errors: list[PreAuditError]
