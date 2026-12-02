from datetime import date, time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api import schemas as sc
from app.api.security import require
from app.application import services as svc
from app.infrastructure import exporters
from app.infrastructure.db import get_session

router = APIRouter()
SessionDep = Annotated[Session, Depends(get_session)]


# ---- RF01 ----
@router.post("/children", response_model=sc.ChildOut, status_code=201, tags=["fichas"])
def create_child(body: sc.ChildIn, s: SessionDep, actor=require("children:w")):
    return svc.create_child(s, body.model_dump(), actor)


@router.get("/children", response_model=list[sc.ChildOut], tags=["fichas"])
def list_children(s: SessionDep, active_only: bool = True, actor=require("read")):
    return svc.list_children(s, active_only)


@router.patch("/children/{code}", response_model=sc.ChildOut, tags=["fichas"])
def patch_child(code: str, body: sc.ChildPatch, s: SessionDep, actor=require("children:w")):
    return svc.update_child(s, code, body.model_dump(), actor)


@router.delete("/children/{code}", response_model=sc.ChildOut, tags=["fichas"])
def deactivate_child(code: str, s: SessionDep, end_date: date | None = None, actor=require("children:w")):
    return svc.deactivate_child(s, code, end_date or date.today(), actor)


# ---- RF02 ----
@router.post("/attendance", status_code=201, tags=["asistencia"])
def post_attendance(body: sc.AttendanceBatch, s: SessionDep, actor=require("attendance:w")):
    return svc.record_attendance(s, [r.model_dump() for r in body.records], actor)


# ---- RF03 ----
@router.get("/eligibility/{child_code}", tags=["subsidio"])
def eligibility(child_code: str, period: str, s: SessionDep, actor=require("read")):
    return svc.eligibility(s, child_code, period)


# ---- RF07 / RF08 ----
@router.post("/educators", status_code=201, tags=["personal"])
def create_educator(body: sc.EducatorIn, s: SessionDep, actor=require("staff:w")):
    return svc.create_educator(s, body.model_dump(), actor)


@router.post("/shifts", status_code=201, tags=["personal"])
def create_shift(body: sc.ShiftIn, s: SessionDep, actor=require("staff:w")):
    return svc.create_shift(s, body.model_dump(), actor)


@router.get("/staff-hours", tags=["personal"])
def staff_hours(room: str, day: date, s: SessionDep, actor=require("read")):
    return svc.staff_hours(s, room, day)


@router.get("/ratios/day", tags=["ratios"])
def ratios_day(room: str, day: date, s: SessionDep, resting: bool = False, only_violations: bool = False,
               actor=require("read")):
    return svc.ratio_day(s, room, day, resting, only_violations)


@router.get("/ratios/at", tags=["ratios"])
def ratios_at(room: str, day: date, at: time, s: SessionDep, resting: bool = False, actor=require("read")):
    slots = svc.ratio_day(s, room, day, resting)
    hhmm = f"{at.hour:02d}:{(at.minute // 30) * 30:02d}"
    return next((x for x in slots if x["time"] == hhmm), {"time": hhmm, "note": "Fuera del horario 07:00-18:00"})


# ---- RF05 / RF06 ----
@router.post("/billing/run", status_code=201, tags=["facturación"])
def billing_run(body: sc.BillingRunIn, s: SessionDep, actor=require("billing:w")):
    return svc.run_billing(s, body.period, actor)


@router.get("/invoices", tags=["facturación"])
def invoices(period: str, s: SessionDep, child: str | None = None, actor=require("read")):
    return svc.list_invoices(s, period, child)


@router.post("/payments", status_code=201, tags=["facturación"])
def payments(body: sc.PaymentIn, s: SessionDep, actor=require("payments:w")):
    return svc.register_payment(s, body.invoice_id, body.amount, body.paid_on, actor)


# ---- RF09 / RF10 ----
@router.get("/exports/{kind}/preaudit", tags=["exportación"])
def preaudit(kind: Literal["attendance", "billing"], period: str, s: SessionDep, actor=require("export")):
    return svc.preaudit(s, kind, period)[1]


@router.get("/exports/{kind}", tags=["exportación"])
def export(kind: Literal["attendance", "billing"], period: str, s: SessionDep,
           fmt: Annotated[Literal["csv", "json"], Query(alias="format")] = "csv", actor=require("export")):
    rows, report = svc.preaudit(s, kind, period)
    if not report.ok:
        return Response(report.model_dump_json(), status_code=422, media_type="application/json")
    data = [r.model_dump(mode="json") for r in rows]
    svc.audit(s, actor, "export", kind, period, f"{len(data)} filas, {fmt}")
    s.commit()
    if fmt == "json":
        return Response(exporters.to_json(kind, period, data), media_type="application/json; charset=utf-8")
    return Response(exporters.to_csv(data), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{kind}_{period}.csv"'})


# ---- RF12 ----
@router.get("/audit", tags=["auditoría"])
def audit_log(s: SessionDep, limit: int = 50, actor=require("audit:r")):
    return svc.list_audit(s, limit)


# ---- RF11 ----
@router.get("/dashboard", tags=["tablero"])
def dashboard(period: str, s: SessionDep, day: date | None = None, actor=require("read")):
    return svc.dashboard(s, period, day)
