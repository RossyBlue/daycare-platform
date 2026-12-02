"""Carga la matriz de reglas. Sin dependencias de framework (RNF04)."""
import json
from functools import lru_cache
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "rules" / "alberta.json"


@lru_cache(maxsize=4)
def load_rules(path: str | None = None) -> dict:
    with open(path or DEFAULT_PATH, encoding="utf-8") as f:
        return json.load(f)
