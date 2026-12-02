import os
import uuid
import warnings
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.main import app
from app.infrastructure.config import DATABASE_URL
from app.infrastructure.db import get_session
from app.infrastructure.models import Base
from app.infrastructure.seed import seed_rooms, seed_rules

DIRECTOR = {"X-User": "rosa", "X-Role": "director"}
EDUCATOR = {"X-User": "ana", "X-Role": "educator"}
ACCOUNTING = {"X-User": "pedro", "X-Role": "accounting"}


def make_engine():
    """Motor de pruebas. PostgreSQL (TEST_DATABASE_URL o DATABASE_URL) con un esquema temporal aislado, para no
    tocar los datos de la demo. Si no hay PostgreSQL y no se exige (REQUIRE_POSTGRES=1), cae a SQLite en memoria."""
    url = os.getenv("TEST_DATABASE_URL") or DATABASE_URL
    try:
        admin = create_engine(url, connect_args={"connect_timeout": 3})
        with admin.connect() as c:
            c.execute(text("SELECT 1"))
    except Exception:
        if os.getenv("REQUIRE_POSTGRES") == "1":
            raise
        warnings.warn("PostgreSQL no disponible: las pruebas usan SQLite (modo degradado).", stacklevel=2)
        return create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}), lambda: None
    schema = "t_" + uuid.uuid4().hex[:10]
    with admin.begin() as c:
        c.execute(text(f'CREATE SCHEMA "{schema}"'))
    eng = create_engine(url, connect_args={"options": f"-csearch_path={schema}"})

    def cleanup():
        eng.dispose()
        with admin.begin() as c:
            c.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()
    return eng, cleanup


@pytest.fixture
def session():
    engine, cleanup = make_engine()
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as s:
        seed_rules(s)
        seed_rooms(s)
        yield s
    cleanup()


@pytest.fixture
def client(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def new_child(client, code="C1", room="ROOM-PRESCH3", fee="1100.00", **kw):
    body = {"code": code, "first_name": "Sofía", "last_name": "Pérez", "birth_date": "2023-01-15",
            "guardian_name": "María Pérez", "guardian_email": "maria@example.invalid", "room_code": room,
            "monthly_center_fee": fee, "start_date": "2026-01-01", **kw}
    return client.post("/children", json=body, headers=DIRECTOR)


def attend(client, code, days, hours_in="08:00", hours_out="13:00", room="ROOM-PRESCH3", month="2026-10"):
    recs = [{"child_code": code, "room_code": room, "day": f"{month}-{d:02d}", "check_in": hours_in,
             "check_out": hours_out} for d in days]
    return client.post("/attendance", json={"records": recs}, headers=EDUCATOR)


@pytest.fixture(scope="module")
def loaded(tmp_path_factory):
    """Mes completo con 200 niños y 30 educadores sintéticos (para RNF01 y E2E)."""
    import subprocess
    import sys

    from app.infrastructure.seed import load_synthetic
    folder = tmp_path_factory.mktemp("syn")
    subprocess.run([sys.executable, "scripts/generate_synthetic.py", "--out", str(folder)], check=True,
                   capture_output=True)
    engine, cleanup = make_engine()
    Base.metadata.create_all(engine)
    s = Session(engine, expire_on_commit=False)
    seed_rules(s)
    seed_rooms(s)
    load_synthetic(s, folder)
    app.dependency_overrides[get_session] = lambda: s
    yield TestClient(app), s
    app.dependency_overrides.clear()
    s.close()
    cleanup()


TODAY = date(2026, 11, 23)
