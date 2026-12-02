"""RNF01 (medido en entorno local con SQLite en memoria; en PostgreSQL se repite con docker compose)."""
import statistics
import time

import pytest

from tests.conftest import DIRECTOR

pytestmark = pytest.mark.req("RNF01")


def _p95(samples):
    return statistics.quantiles(samples, n=100)[94] * 1000


def test_rnf01_p95_under_200ms_for_rule_endpoints(loaded):
    client, _ = loaded
    calls = [("/eligibility/C0001?period=2026-10", None), ("/ratios/day?room=ROOM-INFANT&day=2026-10-06", None),
             ("/ratios/at?room=ROOM-PRESCH3&day=2026-10-06&at=10:00", None)]
    times = []
    for _i in range(60):
        for url, _b in calls:
            t0 = time.perf_counter()
            assert client.get(url, headers=DIRECTOR).status_code == 200
            times.append(time.perf_counter() - t0)
    p95 = _p95(times)
    print(f"p95={p95:.1f} ms sobre {len(times)} llamadas")
    assert p95 < 200


def test_rnf01_monthly_close_under_30s_and_audit_ok(loaded):
    client, _ = loaded
    t0 = time.perf_counter()
    r = client.post("/billing/run", json={"period": "2026-10"}, headers=DIRECTOR)
    elapsed = time.perf_counter() - t0
    print(f"cierre mensual: {r.json()['invoices']} facturas en {elapsed:.2f} s")
    assert r.status_code == 201 and r.json()["invoices"] == 200 and elapsed <= 30
    rep = client.get("/exports/billing/preaudit?period=2026-10", headers=DIRECTOR).json()
    assert rep["ok"] and rep["total"] == 200


def test_oe3_attendance_export_of_synthetic_month_validates_100_percent(loaded):
    client, _ = loaded
    rep = client.get("/exports/attendance/preaudit?period=2026-10", headers=DIRECTOR).json()
    print(f"asistencia: {rep['total']} registros, {rep['valid']} válidos")
    assert rep["total"] >= 500 and rep["ok"] and rep["valid"] == rep["total"]
