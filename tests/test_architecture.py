import pytest

"""RNF04: el dominio no depende de capas externas ni de frameworks."""
import re
from pathlib import Path

pytestmark = pytest.mark.req("RNF04")


FORBIDDEN = re.compile(r"^\s*(from|import)\s+(fastapi|pydantic|sqlalchemy|psycopg|app\.api|app\.infrastructure)", re.MULTILINE)


def test_domain_is_independent():
    for f in Path("app/domain").glob("*.py"):
        assert not FORBIDDEN.search(f.read_text(encoding="utf-8")), f"{f} viola la regla de dependencias"


def test_application_has_no_sql_and_api_has_no_data_access():
    """Los repositorios (infraestructura) concentran las consultas; los generadores CSV/JSON no viven en la API."""
    svc = Path("app/application/services.py").read_text(encoding="utf-8")
    assert "select(" not in svc and ".query(" not in svc, "la capa de aplicación no debe escribir consultas"
    for f in Path("app/api").rglob("*.py"):
        txt = f.read_text(encoding="utf-8")
        assert "import csv" not in txt and "infrastructure.models" not in txt, f"{f} accede a datos directamente"
    assert Path("app/infrastructure/repositories.py").exists() and Path("app/infrastructure/exporters.py").exists()
