"""Prepara todo y arranca la API:  python scripts/quickstart.py
1) asegura PostgreSQL (si no responde e instaló Docker, ejecuta `docker compose up -d db`)
2) crea tablas, carga reglas de Alberta y datos sintéticos (solo si la base está vacía)
3) inicia el servidor.   Opciones: --no-run  --reset  --port 8000"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

ap = argparse.ArgumentParser()
ap.add_argument("--no-run", action="store_true")
ap.add_argument("--reset", action="store_true")
ap.add_argument("--port", type=int, default=8000)
a = ap.parse_args()


def db_ok() -> bool:
    from sqlalchemy import create_engine, text

    from app.infrastructure.config import DATABASE_URL
    try:
        eng = create_engine(DATABASE_URL, connect_args={"connect_timeout": 3})
        with eng.connect() as c:
            c.execute(text("SELECT 1"))
        return True
    except Exception:  # noqa: BLE001
        return False


if not db_ok():
    if shutil.which("docker"):
        print("PostgreSQL no responde: iniciando con Docker (docker compose up -d db)...")
        subprocess.run(["docker", "compose", "up", "-d", "db"], check=False)
        for _ in range(40):
            if db_ok():
                break
            time.sleep(1.5)
    if not db_ok():
        sys.exit("\nNo hay PostgreSQL disponible. Abra Docker Desktop y ejecute:  docker compose up -d db\n"
                 "(o defina DATABASE_URL apuntando a su servidor PostgreSQL) y repita este comando.")
cmd = [sys.executable, "scripts/init_db.py", "--demo"] + (["--reset"] if a.reset else [])
subprocess.run(cmd, check=True)
if a.no_run:
    sys.exit(0)
print(f"\nListo. Abra en el navegador:  http://127.0.0.1:{a.port}/   (API: /docs)   Ctrl+C para detener\n")
subprocess.run([sys.executable, "-m", "uvicorn", "app.api.main:app", "--port", str(a.port)], check=False)
