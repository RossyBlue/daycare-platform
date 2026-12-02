"""Genera el diccionario de datos y el diagrama ER (Mermaid) desde el modelo."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.infrastructure.models import Base

tables = Base.metadata.sorted_tables
md = ["# Diccionario de datos", "", f"Generado automáticamente desde `app/infrastructure/models.py` ({len(tables)} tablas).", ""]
n_cols = 0
for t in tables:
    md += [f"## {t.name}", "", "| Atributo | Tipo | Nulo | Clave | Descripción |", "|---|---|---|---|---|"]
    for c in t.columns:
        n_cols += 1
        key = "PK" if c.primary_key else (f"FK → {list(c.foreign_keys)[0].target_fullname}" if c.foreign_keys else "")
        if c.unique:
            key = (key + " UQ").strip()
        md.append(f"| {c.name} | {c.type!s} | {'sí' if c.nullable else 'no'} | {key} | {c.comment or ''} |")
    for uc in [x for x in t.constraints if x.__class__.__name__ == "UniqueConstraint" and len(x.columns) > 1]:
        md.append(f"\nRestricción única: ({', '.join(c.name for c in uc.columns)})")
    md.append("")
md.append(f"**Cobertura**: {sum(1 for t in tables for c in t.columns if c.comment)}/{n_cols} atributos con descripción.")
(ROOT / "docs" / "diccionario_datos.md").write_text("\n".join(md), encoding="utf-8")

er = ["erDiagram"]
for t in tables:
    er.append(f"  {t.name} {{")
    for c in t.columns:
        tag = " PK" if c.primary_key else (" FK" if c.foreign_keys else "")
        er.append(f"    {str(c.type).split('(')[0].lower()} {c.name}{tag}")
    er.append("  }")
for t in tables:
    for c in t.columns:
        for fk in c.foreign_keys:
            er.append(f'  {fk.column.table.name} ||--o{{ {t.name} : "{c.name}"')
(ROOT / "docs" / "modelo_er.mmd").write_text("\n".join(er), encoding="utf-8")
print(f"Diccionario: {len(tables)} tablas, {n_cols} atributos; ER generado")
