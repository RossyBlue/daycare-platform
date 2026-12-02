"""Generador de archivos CSV/JSON (capa de infraestructura). Recibe filas ya validadas por esquema."""
import csv
import io
import json


def to_csv(records: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(records[0].keys()) if records else ["schema_version"])
    w.writeheader()
    w.writerows(records)
    return buf.getvalue().encode("utf-8")


def to_json(kind: str, period: str, records: list[dict]) -> bytes:
    return json.dumps({"schema_version": f"{kind}.v1", "period": period, "records": records},
                      ensure_ascii=False).encode("utf-8")
