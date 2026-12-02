"""Pruebas funcionales de los requerimientos (cada una declara qué RF/RNF verifica)."""
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.application import services as svc
from app.application.export_schemas import AttendanceRow
from app.domain.billing import split_billing
from app.infrastructure.models import Attendance, AuditLog, Base, FeeTier, Invoice
from tests.conftest import ACCOUNTING, DIRECTOR, EDUCATOR, attend, new_child


# ---------------- RF01 ----------------
@pytest.mark.req("RF01")
def test_rf01_create_edit_and_deactivate_child(client):
    r = new_child(client)
    assert r.status_code == 201 and r.json()["room_code"] == "ROOM-PRESCH3"
    assert client.patch("/children/C1", json={"last_name": "Soto"}, headers=DIRECTOR).json()["last_name"] == "Soto"
    assert len(client.get("/children", headers=DIRECTOR).json()) == 1
    assert client.delete("/children/C1?end_date=2026-11-01", headers=DIRECTOR).json()["end_date"] == "2026-11-01"
    assert client.get("/children", headers=DIRECTOR).json() == []  # baja lógica


@pytest.mark.req("RF01")
def test_rf01_required_fields_and_referential_integrity(client):
    bad = client.post("/children", json={"code": "X"}, headers=DIRECTOR)
    assert bad.status_code == 422
    assert new_child(client, code="C9", room="ROOM-NOPE").status_code == 404
    assert new_child(client).status_code == 201
    assert new_child(client).status_code == 409  # código duplicado


# ---------------- RF02 / RNF08 ----------------
@pytest.mark.req("RF02", "RNF08")
def test_rf02_whole_group_in_one_request_and_hours(client):
    new_child(client, "C1")
    new_child(client, "C2")
    recs = [{"child_code": c, "room_code": "ROOM-PRESCH3", "day": "2026-10-05", "check_in": "07:30",
             "check_out": "16:00"} for c in ("C1", "C2")]
    r = client.post("/attendance", json={"records": recs}, headers=EDUCATOR)  # 1 solo paso para el grupo
    assert r.status_code == 201
    assert [x["hours"] for x in r.json()] == ["8.50", "8.50"]


@pytest.mark.req("RF02")
def test_rf02_invalid_and_duplicate_attendance_rejected_atomically(client, session):
    new_child(client)
    assert attend(client, "C1", [1], "10:00", "09:00").status_code == 422
    assert attend(client, "C1", [1]).status_code == 201
    assert attend(client, "C1", [2, 1]).status_code == 409  # el lote entero se revierte
    assert session.scalar(select(func.count()).select_from(Attendance)) == 1


# ---------------- RF03 ----------------
@pytest.mark.req("RF03")
def test_rf03_eligibility_matches_rule_matrix(client):
    new_child(client)
    attend(client, "C1", range(1, 21))                        # 20 días x 5 h = 100 h
    e = client.get("/eligibility/C1?period=2026-10", headers=DIRECTOR).json()
    assert e["tier"] == "FULL_TIME" and e["monthly_parent_fee"] == "326.25"
    new_child(client, "C2")
    attend(client, "C2", range(1, 20))                        # 95 h
    assert client.get("/eligibility/C2?period=2026-10", headers=DIRECTOR).json()["tier"] == "PART_TIME"
    new_child(client, "C3")
    attend(client, "C3", range(1, 10))                        # 45 h
    assert client.get("/eligibility/C3?period=2026-10", headers=DIRECTOR).json()["tier"] is None


# ---------------- RF04 / RNF07 ----------------
@pytest.mark.req("RF04", "RNF07")
def test_rf04_changing_a_parameter_changes_results_without_code(client, session):
    new_child(client)
    attend(client, "C1", range(1, 21))
    session.query(FeeTier).filter(FeeTier.code == "FULL_TIME").update({"monthly_fee": Decimal("300.00")})
    session.commit()
    client.post("/billing/run", json={"period": "2026-10"}, headers=DIRECTOR)
    assert client.get("/invoices?period=2026-10", headers=DIRECTOR).json()[0]["parent_fee"] == "300.00"


@pytest.mark.req("RF04")
def test_rf04_validity_history_is_kept(client, session):
    new_child(client)
    attend(client, "C1", range(1, 21))
    old = session.scalar(select(FeeTier).where(FeeTier.code == "FULL_TIME"))
    old.valid_to = date(2026, 9, 30)
    session.add(FeeTier(code="FULL_TIME", min_hours=100, max_hours=None, monthly_fee=Decimal("250.00"),
                        valid_from=date(2026, 10, 1)))
    session.commit()
    assert svc.eligibility(session, "C1", "2026-10")["monthly_parent_fee"] == Decimal("250.00")
    old_tiers = svc.get_rules(session, date(2026, 9, 15))["parent_fees"]["tiers"]
    assert next(x for x in old_tiers if x["code"] == "FULL_TIME")["monthly_fee"] == "326.25"


# ---------------- RF05 / RNF02 ----------------
@pytest.mark.req("RF05")
@pytest.mark.parametrize("center,hours", [("1100.00", 120), ("1100.00", 60), ("1100.00", 10), ("200.00", 120),
                                           ("1000.005", 100), ("0", 100), ("1234.56", 99.99)])
def test_rf05_parent_plus_state_equals_total(center, hours):
    sp = split_billing(center, hours)
    assert sp.parent_fee + sp.state_contribution == sp.center_fee
    assert sp.state_contribution >= 0


@pytest.mark.req("RF05")
def test_rf05_rounding_rule_half_up():
    assert split_billing("1000.005", 120).center_fee == Decimal("1000.01")


@pytest.mark.req("RF05")
def test_rf05_billing_run_and_no_double_billing(client):
    new_child(client)
    attend(client, "C1", range(1, 21))
    r = client.post("/billing/run", json={"period": "2026-10"}, headers=DIRECTOR)
    assert r.status_code == 201 and r.json()["invoices"] == 1
    inv = client.get("/invoices?period=2026-10", headers=DIRECTOR).json()[0]
    assert Decimal(inv["parent_fee"]) + Decimal(inv["state_contribution"]) == Decimal(inv["center_fee"])
    assert client.post("/billing/run", json={"period": "2026-10"}, headers=DIRECTOR).status_code == 409


@pytest.mark.req("RNF02", "RF05")
def test_rnf02_simulated_failure_rolls_back_everything(client, session):
    for i in range(1, 6):
        new_child(client, f"C{i}")
        attend(client, f"C{i}", range(1, 21))
    audit_before = session.scalar(select(func.count()).select_from(AuditLog))

    def boom(code):
        if code == "C4":
            raise RuntimeError("falla simulada")
    from app.api.security import Actor
    from tests.conftest import DIRECTOR as _d  # noqa: F401
    with pytest.raises(RuntimeError):
        svc.run_billing(session, "2026-10", Actor("rosa", "director"), fail_hook=boom)
    assert session.scalar(select(func.count()).select_from(Invoice)) == 0
    assert session.scalar(select(func.count()).select_from(AuditLog)) == audit_before


# ---------------- RF06 ----------------
@pytest.mark.req("RF06")
def test_rf06_balance_is_billed_minus_paid(client):
    new_child(client)
    attend(client, "C1", range(1, 21))
    client.post("/billing/run", json={"period": "2026-10"}, headers=ACCOUNTING)
    inv = client.get("/invoices?period=2026-10", headers=ACCOUNTING).json()[0]
    r = client.post("/payments", json={"invoice_id": inv["id"], "amount": "100.00", "paid_on": "2026-11-05"},
                    headers=ACCOUNTING)
    assert Decimal(r.json()["balance"]) == Decimal(inv["parent_fee"]) - Decimal("100.00")


# ---------------- RF07 / RF08 ----------------
def _staff(client, n, room="ROOM-INFANT"):
    for i in range(n):
        client.post("/educators", json={"code": f"E{i}", "name": f"Edu {i}", "certification": "Level 2"},
                    headers=DIRECTOR)
        r = client.post("/shifts", json={"educator_code": f"E{i}", "room_code": room, "day": "2026-10-05",
                                         "start_time": "07:00", "end_time": "15:00"}, headers=DIRECTOR)
        assert r.status_code == 201


@pytest.mark.req("RF07")
def test_rf07_staff_hours_per_room(client):
    _staff(client, 2)
    r = client.get("/staff-hours?room=ROOM-INFANT&day=2026-10-05", headers=DIRECTOR).json()
    assert r["educators"] == 2 and r["staff_hours"] == 16.0


@pytest.mark.req("RF08")
@pytest.mark.parametrize("children,educators,ok", [(3, 1, True), (4, 1, False), (6, 2, True), (7, 2, False)])
def test_rf08_ratio_alerts_by_room_and_slot(client, children, educators, ok):
    _staff(client, educators)
    for i in range(children):
        new_child(client, f"K{i}", room="ROOM-INFANT", fee="1500.00", birth_date="2026-03-01")
        attend(client, f"K{i}", [5], "08:00", "12:00", room="ROOM-INFANT")
    slot = client.get("/ratios/at?room=ROOM-INFANT&day=2026-10-05&at=09:00", headers=DIRECTOR).json()
    assert slot["compliant"] is ok
    assert bool(slot["alerts"]) is (not ok)
    viol = client.get("/ratios/day?room=ROOM-INFANT&day=2026-10-05&only_violations=true", headers=DIRECTOR).json()
    assert (len(viol) == 0) is ok


# ---------------- RF09 / RF10 / RNF06 ----------------
@pytest.mark.req("RF09", "RNF06")
def test_rf09_exports_validate_against_schema_utf8(client):
    new_child(client)
    attend(client, "C1", range(1, 6))
    csv_r = client.get("/exports/attendance?period=2026-10&format=csv", headers=DIRECTOR)
    assert csv_r.status_code == 200 and "utf-8" in csv_r.headers["content-type"]
    lines = csv_r.content.decode("utf-8").strip().splitlines()
    assert lines[0].startswith("schema_version,child_code") and len(lines) == 6
    js = client.get("/exports/attendance?period=2026-10&format=json", headers=DIRECTOR).json()
    assert js["schema_version"] == "attendance.v1"
    for rec in js["records"]:
        AttendanceRow.model_validate(rec)  # 100 % validan contra el esquema vigente


@pytest.mark.req("RF09")
def test_rf09_billing_export(client):
    new_child(client)
    attend(client, "C1", range(1, 21))
    client.post("/billing/run", json={"period": "2026-10"}, headers=DIRECTOR)
    js = client.get("/exports/billing?period=2026-10&format=json", headers=ACCOUNTING).json()
    assert js["schema_version"] == "billing.v1" and len(js["records"]) == 1


@pytest.mark.req("RF10")
def test_rf10_preaudit_detects_all_seeded_errors(client, session):
    from datetime import time

    from app.infrastructure.models import Child
    new_child(client, "C1")
    attend(client, "C1", [1, 2])
    c = session.scalar(select(Child).where(Child.code == "C1"))
    session.add_all([
        Attendance(child_id=c.id, room_id=1, day=date(2026, 10, 3), check_in=time(9), check_out=time(8)),   # salida < entrada
        Attendance(child_id=c.id, room_id=1, day=date(2026, 10, 4), check_in=time(5), check_out=time(23)),  # 18 h > 14 h
        Attendance(child_id=c.id, room_id=1, day=date(2025, 5, 1), check_in=time(8), check_out=time(12)),   # fuera de periodo (ignorada)
    ])
    session.commit()
    rep = client.get("/exports/attendance/preaudit?period=2026-10", headers=DIRECTOR).json()
    causes = {e["record"]: e["cause"] for e in rep["errors"]}
    assert rep["ok"] is False and rep["total"] == 4 and rep["valid"] == 2
    assert len(causes) == 2 and any("posterior" in v for v in causes.values())
    assert client.get("/exports/attendance?period=2026-10", headers=DIRECTOR).status_code == 422  # no exporta con errores


@pytest.mark.req("RF10")
def test_rf10_detects_attendance_without_enrollment(client, session):
    from datetime import time

    from app.infrastructure.models import Child, Guardian
    g = Guardian(name="X")
    session.add(g)
    session.flush()
    c = Child(code="ORPH", first_name="a", last_name="b", birth_date=date(2023, 1, 1), guardian_id=g.id)
    session.add(c)
    session.flush()
    session.add(Attendance(child_id=c.id, room_id=1, day=date(2026, 10, 1), check_in=time(8), check_out=time(12)))
    session.commit()
    rep = client.get("/exports/attendance/preaudit?period=2026-10", headers=DIRECTOR).json()
    assert rep["errors"][0]["cause"].startswith("Sin inscripción")


# ---------------- RF12 ----------------
@pytest.mark.req("RF12")
def test_rf12_roles_and_audit_log(client, session):
    new_child(client)
    assert client.post("/billing/run", json={"period": "2026-10"}, headers=EDUCATOR).status_code == 403
    assert client.post("/billing/run", json={"period": "2026-10"}).status_code == 401
    assert client.get("/audit", headers=ACCOUNTING).status_code == 403
    attend(client, "C1", [1])
    log = client.get("/audit", headers=DIRECTOR).json()
    assert {(e["action"], e["entity"], e["user"]) for e in log} >= {("create", "child", "rosa"),
                                                                    ("create", "attendance", "ana")}


# ---------------- RNF03 ----------------
@pytest.mark.req("RNF03")
def test_rnf03_every_reference_column_has_foreign_key_and_dictionary_is_complete():
    exceptions = {"band_code", "entity_id"}  # referencias lógicas: band_code (regla con varias vigencias) y entity_id (bitácora polimórfica)
    for t in Base.metadata.tables.values():
        for c in t.columns:
            if c.name.endswith("_id") and c.name != "id" and c.name not in exceptions:
                assert c.foreign_keys, f"{t.name}.{c.name} sin FK"
            assert c.comment, f"{t.name}.{c.name} sin descripción en el diccionario"


# ---------------- RNF06 ----------------
@pytest.mark.req("RNF06")
def test_rnf06_schema_is_versioned():
    from app.application.export_schemas import BillingRow
    assert AttendanceRow.model_fields["schema_version"].default == "attendance.v1"
    assert BillingRow.model_fields["schema_version"].default == "billing.v1"


# ---------------- RF11 (tablero) ----------------
@pytest.mark.req("RF11")
def test_rf11_dashboard_matches_control_queries(client):
    for i in range(3):
        new_child(client, f"D{i}")
        attend(client, f"D{i}", range(1, 21))
    _staff(client, 1, room="ROOM-PRESCH3")
    client.post("/billing/run", json={"period": "2026-10"}, headers=DIRECTOR)
    dash = client.get("/dashboard?period=2026-10&day=2026-10-05", headers=DIRECTOR).json()
    inv = client.get("/invoices?period=2026-10", headers=DIRECTOR).json()
    assert dash["active_children"] == len(client.get("/children", headers=DIRECTOR).json()) == 3
    assert dash["attendance"]["records"] == 60 and Decimal(dash["attendance"]["hours"]) == Decimal("300.00")
    assert dash["billing"]["invoices"] == len(inv) == 3
    assert Decimal(dash["billing"]["parent_total"]) == sum(Decimal(i["parent_fee"]) for i in inv)
    assert Decimal(dash["billing"]["state_total"]) == sum(Decimal(i["state_contribution"]) for i in inv)
    ctrl = client.get("/ratios/day?room=ROOM-PRESCH3&day=2026-10-05&only_violations=true", headers=DIRECTOR).json()
    row = next(r for r in dash["ratios"] if r["room_code"] == "ROOM-PRESCH3")
    assert row["violations"] == len(ctrl)


# ---------------- Capa de presentación y motor ----------------
@pytest.mark.req("RNF08", "RF11")
def test_presentation_layer_is_served(client):
    r = client.get("/app/")
    assert r.status_code == 200
    assert "Registrar asistencia" in r.text and "Tablero de resumen" in r.text
    assert client.get("/", follow_redirects=False).headers["location"] == "/app/"


@pytest.mark.req("RNF02", "RNF03")
def test_d1_engine_is_postgresql(session):
    if session.bind.dialect.name != "postgresql":
        pytest.skip("Modo degradado: PostgreSQL no disponible (la evidencia exige REQUIRE_POSTGRES=1)")
    assert session.bind.dialect.name == "postgresql"
