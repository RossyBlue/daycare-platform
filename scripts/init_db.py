"""Crea tablas, siembra parámetros normativos y (opcional) datos sintéticos en PostgreSQL.
Uso: python scripts/init_db.py [--demo] [--reset] [--synthetic CARPETA]
  --demo   : si no hay niños, genera y carga datos sintéticos (mes 2026-10)
  --reset  : borra y recrea todas las tablas"""
import argparse
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.infrastructure.db import get_engine
from app.infrastructure.models import Base, Child
from app.infrastructure.seed import load_synthetic, seed_rooms, seed_rules

ap = argparse.ArgumentParser()
ap.add_argument("--synthetic", default=None)
ap.add_argument("--demo", action="store_true")
ap.add_argument("--reset", action="store_true")
a = ap.parse_args()

engine = get_engine()
for i in range(40):  # espera a que PostgreSQL acepte conexiones (arranque del contenedor)
    try:
        with engine.connect() as c:
            c.execute(text("SELECT 1"))
        break
    except Exception as e:  # noqa: BLE001
        if i == 39:
            sys.exit(f"No se pudo conectar a PostgreSQL: {e}")
        time.sleep(1.5)

if a.reset:
    Base.metadata.drop_all(engine)
Base.metadata.create_all(engine)
with Session(engine) as s:
    seed_rules(s)
    seed_rooms(s)
    folder = a.synthetic
    if a.demo and not s.scalar(select(func.count()).select_from(Child)):
        folder = tempfile.mkdtemp()
        subprocess.run([sys.executable, str(Path(__file__).parent / "generate_synthetic.py"), "--out", folder], check=True)
    if folder and not s.scalar(select(func.count()).select_from(Child)):
        print(load_synthetic(s, folder))
print("Base de datos PostgreSQL lista")
