from fastapi.testclient import TestClient

from app.api.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_rules_endpoint():
    assert client.get("/rules/alberta").json()["jurisdiction"] == "Alberta"


def test_ratio_endpoint():
    r = client.post("/rules/ratio", json={"ages_months": [6, 6, 6, 6], "educators": 1})
    body = r.json()
    assert r.status_code == 200 and body["compliant"] is False and body["required_educators"] == 2


def test_ratio_mixed_invalid_returns_422():
    r = client.post("/rules/ratio", json={"ages_months": [10, 30], "educators": 2})
    assert r.status_code == 422


def test_fee_endpoint():
    assert client.get("/rules/parent-fee", params={"hours": 120}).json()["tier"] == "FULL_TIME"
