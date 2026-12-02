from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.encoders import ENCODERS_BY_TYPE
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.routers import operations, rules
from app.application.errors import ConflictError, InvalidDataError, NotFoundError

# Los montos se serializan como texto exacto ("326.25"), nunca como float
ENCODERS_BY_TYPE[Decimal] = lambda d: format(d, "f")

app = FastAPI(title="Plataforma de gestión para centros de educación inicial", version="0.2.0")
STATIC = Path(__file__).resolve().parents[1] / "presentation" / "static"
app.include_router(rules.router)
app.include_router(operations.router)


@app.exception_handler(NotFoundError)
def _nf(_: Request, e: NotFoundError):
    return JSONResponse({"detail": str(e)}, status_code=404)


@app.exception_handler(ConflictError)
def _cf(_: Request, e: ConflictError):
    return JSONResponse({"detail": str(e)}, status_code=409)


@app.exception_handler(InvalidDataError)
def _iv(_: Request, e: InvalidDataError):
    return JSONResponse({"detail": str(e)}, status_code=422)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/app/")  # la raíz lleva al prototipo web (capa de presentación)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
def health_db():
    from app.infrastructure.db import ping  # import perezoso: la API arranca sin BD
    return {"db": "ok" if ping() else "error"}


# Capa de presentación: prototipo web (formularios de asistencia y tablero de resumen)
app.mount("/app", StaticFiles(directory=STATIC, html=True), name="presentation")
