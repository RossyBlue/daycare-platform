"""Genera la evidencia (pruebas CONTRA POSTGRESQL + cobertura + diccionario + ER + matriz).
Requiere PostgreSQL en marcha (docker compose up -d db).  python scripts/evidence.py"""
import os
import subprocess
import sys
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])
env = {**os.environ, "REQUIRE_POSTGRES": "1"}
r = subprocess.run([sys.executable, "-m", "pytest", "-q", "--junitxml=docs/evidencia/junit.xml",
                    "--cov=app.domain", "--cov=app.application", "--cov-report=term", "-s"], env=env, check=False)
subprocess.run([sys.executable, "scripts/build_docs.py"], check=True)
subprocess.run([sys.executable, "scripts/build_matrix.py"], check=True)
sys.exit(r.returncode)
