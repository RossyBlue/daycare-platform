"""Carga de parámetros normativos (RF04) y de datos sintéticos."""
import calendar
import csv
import json
from datetime import date, time
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.rules_loader import DEFAULT_PATH

from .models import Attendance, Child, Educator, Enrollment, FeeTier, Guardian, RatioRule, Room, Shift

# Supuesto SINTÉTICO (no es dato oficial): tarifa completa del centro por banda
BAND_FEES = {"INFANT": "1500.00", "TODDLER1": "1400.00", "TODDLER2": "1300.00",
             "PRESCH3": "1100.00", "PRESCH4": "1000.00"}


def seed_rules(s: Session, path: Path = DEFAULT_PATH) -> None:
    if s.scalar(select(RatioRule.id).limit(1)):
        return
    rules = json.loads(Path(path).read_text(encoding="utf-8"))
    vf = date.fromisoformat(rules["valid_from"])
    for b in rules["ratios"]["bands"]:
        s.add(RatioRule(band_code=b["code"], min_months=b["min_months"], max_months=b["max_months"],
                        ratio=b["ratio"], max_group=b["max_group"], rest_ratio=b["rest_ratio"], valid_from=vf))
    for t in rules["parent_fees"]["tiers"]:
        s.add(FeeTier(code=t["code"], min_hours=t["min_hours_month"], max_hours=t["max_hours_month"],
                      monthly_fee=Decimal(t["monthly_fee"]), valid_from=vf))
    s.commit()


def seed_rooms(s: Session) -> None:
    for code in BAND_FEES:
        if not s.scalar(select(Room.id).where(Room.code == f"ROOM-{code}")):
            s.add(Room(code=f"ROOM-{code}", band_code=code))
    s.commit()


def _rows(folder: Path, name: str):
    with open(folder / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _t(v: str) -> time:
    h, m = v.split(":")
    return time(int(h), int(m))


def load_synthetic(s: Session, folder) -> dict:
    folder = Path(folder)
    rooms = {r.code: r.id for r in s.scalars(select(Room))}
    gmap = {}
    for g in _rows(folder, "guardians.csv"):
        obj = Guardian(name=g["name"], email=g["email"])
        s.add(obj)
        gmap[g["guardian_id"]] = obj
    s.flush()
    cmap = {}
    for c in _rows(folder, "children.csv"):
        obj = Child(code=c["child_id"], first_name=c["first_name"], last_name=c["last_name"],
                    birth_date=date.fromisoformat(c["birth_date"]), guardian_id=gmap[c["guardian_id"]].id)
        s.add(obj)
        cmap[c["child_id"]] = (obj, c)
    s.flush()
    for obj, c in cmap.values():
        s.add(Enrollment(child_id=obj.id, room_id=rooms[c["room"]],
                         monthly_center_fee=Decimal(BAND_FEES[c["band"]]), start_date=date(2026, 1, 1)))
    att = _rows(folder, "attendance.csv")
    for a in att:
        s.add(Attendance(child_id=cmap[a["child_id"]][0].id, room_id=rooms[a["room"]],
                         day=date.fromisoformat(a["date"]), check_in=_t(a["check_in"]),
                         check_out=_t(a["check_out"])))
    first = date.fromisoformat(min(a["date"] for a in att))
    n_days = calendar.monthrange(first.year, first.month)[1]
    n_shifts = 0
    for e in _rows(folder, "educators.csv"):
        obj = Educator(code=e["educator_id"], name=e["name"], certification=e["certification"])
        s.add(obj)
        s.flush()
        for d in range(1, n_days + 1):
            day = date(first.year, first.month, d)
            if day.weekday() < 5:
                s.add(Shift(educator_id=obj.id, room_id=rooms[e["room"]], day=day,
                            start_time=time(7, 0), end_time=time(17, 30)))
                n_shifts += 1
    s.commit()
    return {"children": len(cmap), "attendance": len(att), "shifts": n_shifts}
