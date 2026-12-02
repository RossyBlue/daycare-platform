"""Matriz requisitos <-> pruebas <-> resultado, a partir de las marcas @pytest.mark.req y del junit.xml.
Uso: pytest --junitxml=docs/evidencia/junit.xml && python scripts/build_matrix.py"""
import ast
import csv
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQS = {  # id: (descripción corta, prioridad, estado de implementación)
    "RF01": ("Gestión de fichas e inscripciones", "Must", "Implementado"),
    "RF02": ("Registro de asistencia diaria", "Must", "Implementado"),
    "RF03": ("Elegibilidad de subsidio (tarifa plana por horas)", "Must", "Implementado"),
    "RF04": ("Parametrización normativa con vigencia", "Must", "Implementado"),
    "RF05": ("Cálculo de split billing", "Must", "Implementado (supuesto: aporte = tarifa centro − tarifa plana)"),
    "RF06": ("Facturación y pagos", "Should", "Implementado (estado de cuenta por API)"),
    "RF07": ("Personal y turnos", "Should", "Implementado"),
    "RF08": ("Verificación de ratios educador/niño", "Must", "Implementado"),
    "RF09": ("Exportación CSV/JSON", "Must", "Implementado (asistencia y facturación)"),
    "RF10": ("Pre-auditoría y validación", "Must", "Implementado"),
    "RF11": ("Tableros de resumen", "Could", "Implementado (tablero web y endpoint /dashboard)"),
    "RF12": ("Roles y bitácora de auditoría", "Must", "Implementado (roles por cabecera; sin tokens)"),
    "RNF01": ("Desempeño: p95 < 200 ms; cierre ≤ 30 s", "Must", "Medido en local con PostgreSQL"),
    "RNF02": ("Atomicidad ACID de operaciones críticas", "Must", "Implementado"),
    "RNF03": ("Modelo en 3FN con integridad referencial", "Must", "Implementado (ver docs/verificacion_3fn.md)"),
    "RNF04": ("Capas desacopladas; cobertura ≥ 80 % del dominio", "Must", "Implementado"),
    "RNF05": ("Seguridad y privacidad (TLS, cifrado en reposo)", "Must", "Parcial: solo datos sintéticos y roles; TLS/cifrado pendientes"),
    "RNF06": ("Esquemas de exportación versionados", "Must", "Implementado"),
    "RNF07": ("Cambios normativos por configuración", "Should", "Implementado"),
    "RNF08": ("Usabilidad: asistencia en ≤ 3 pasos", "Should", "Parcial: formulario web de asistencia de grupo en 1 paso; falta recorrido cognitivo con usuarios"),
}


def marks_by_test():
    out = defaultdict(set)
    for f in (ROOT / "tests").glob("test_*.py"):
        tree = ast.parse(f.read_text(encoding="utf-8"))

        def ids(dec):
            if isinstance(dec, ast.Call) and getattr(dec.func, "attr", "") == "req":
                return [a.value for a in dec.args if isinstance(a, ast.Constant)]
            return []
        module_ids = []
        for node in tree.body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "pytestmark":
                module_ids = ids(node.value)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                for r in module_ids + [i for d in node.decorator_list for i in ids(d)]:
                    out[(f.stem, node.name)].add(r)
    return out


def results():
    res = defaultdict(lambda: "passed")
    for tc in ET.parse(ROOT / "docs" / "evidencia" / "junit.xml").getroot().iter("testcase"):
        mod = tc.get("classname", "").split(".")[-1]
        name = tc.get("name").split("[")[0]
        res.setdefault((mod, name), "passed")
        if tc.find("failure") is not None or tc.find("error") is not None:
            res[(mod, name)] = "failed"
        elif tc.find("skipped") is not None and res[(mod, name)] != "failed":
            res[(mod, name)] = "skipped"
    return res


marks, res = marks_by_test(), results()
by_req = defaultdict(list)
for (mod, name), rs in marks.items():
    for r in rs:
        by_req[r].append((mod, name, res.get((mod, name), "no ejecutada")))

rows = []
for rid, (desc, prio, status) in REQS.items():
    tests = sorted(by_req.get(rid, []))
    if tests:
        verdict = "PASA" if all(t[2] == "passed" for t in tests) else "FALLA"
    else:
        verdict = "SIN PRUEBA AUTOMÁTICA"
    rows.append([rid, desc, prio, status, "; ".join(f"{m}::{n}" for m, n, _ in tests), len(tests), verdict])

with open(ROOT / "docs" / "matriz_requisitos_pruebas.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["ID", "Requerimiento", "Prioridad", "Estado de implementación", "Pruebas", "N.º pruebas", "Resultado"])
    w.writerows(rows)

md = ["# Matriz requisitos ↔ pruebas ↔ resultados", "",
      "Generada con `scripts/build_matrix.py` a partir de las marcas `@pytest.mark.req` y `docs/evidencia/junit.xml`.", "",
      "| ID | Requerimiento | Prior. | Estado | Pruebas | Resultado |", "|---|---|---|---|---|---|"]
for r in rows:
    md.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4].replace('; ', '<br>') or '—'} | **{r[6]}** |")
ok = sum(1 for r in rows if r[6] == "PASA")
md += ["", f"**Resumen**: {ok}/{len(rows)} requerimientos con pruebas automáticas aprobadas; "
       f"{sum(1 for r in rows if r[6] == 'SIN PRUEBA AUTOMÁTICA')} sin prueba automática."]
(ROOT / "docs" / "matriz_requisitos_pruebas.md").write_text("\n".join(md), encoding="utf-8")
print(f"Matriz: {ok}/{len(rows)} requerimientos con pruebas aprobadas")
