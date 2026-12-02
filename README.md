# Plataforma de gestión para centros de educación inicial (Alberta), v0.4

Monolito modular en 4 capas sobre **PostgreSQL 16**: `presentation` (prototipo web) → `api` (FastAPI) → `application` (casos de uso) → `domain` (reglas puras); `infrastructure` (repositorios, exportadores CSV/JSON, PostgreSQL).

## Opción A, todo en Docker (la más simple)
Abra Docker Desktop y, dentro de la carpeta del proyecto:
```bash
docker compose up -d --build
```
Esto levanta PostgreSQL y la API, crea las tablas, carga las reglas de Alberta y los datos sintéticos (solo si la base está vacía). Luego abra:
- **http://localhost:8000/** → prototipo web (formulario de asistencia y tablero)
- **http://localhost:8000/docs** → documentación interactiva de la API (botón *Authorize*: usuario `rosa`, rol `director`)

Ver registros: `docker compose logs -f api`. Detener: `docker compose down` (agregue `-v` para borrar la base).

## Opción B, API en su computador y PostgreSQL en Docker
```bash
python3 -m venv .venv && source .venv/bin/activate      # Windows: py -m venv .venv ; .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/quickstart.py          # inicia PostgreSQL con Docker si hace falta, carga datos y arranca el servidor
```
Para apuntar a otro PostgreSQL: `export DATABASE_URL=postgresql+psycopg://usuario:clave@host:5432/base`.
Empezar de cero: `python scripts/quickstart.py --reset`.

## Pruebas y evidencia (contra PostgreSQL)
```bash
docker compose up -d db
pip install -r requirements-dev.txt
pytest -q                       # usa un esquema temporal de PostgreSQL; no toca los datos de la demo
python scripts/evidence.py      # pruebas + cobertura + diccionario + ER + matriz (carpeta docs/)
```
`evidence.py` exige PostgreSQL (`REQUIRE_POSTGRES=1`). Sin PostgreSQL, `pytest` cae a SQLite en modo degradado y lo avisa.

## Guion de demo (con los datos cargados)
1. Abrir **http://localhost:8000/** → pestaña *Tablero de resumen*: mes `2026-10`, día `2026-10-06`, *Actualizar tablero* (ratios por sala con alertas).
2. *Ejecutar cierre mensual* → facturas, copago y aporte estatal. Repetirlo muestra el rechazo por duplicado.
3. *Descargar CSV facturación* y *asistencia* (pasan por la pre-auditoría).
4. Pestaña *Registrar asistencia*: elegir sala y fecha, *Cargar niños*, ajustar horarios y *Registrar asistencia del grupo*.
5. En `/docs`: cambiar el rol a `educator` y probar `POST /billing/run` → 403; luego `GET /audit` con rol `director`.

## Arquitectura (dónde está cada cosa)
| Capa | Carpeta | Contenido |
|---|---|---|
| Presentación | `app/presentation/static/` | Formularios de asistencia y tablero (HTML/JS) |
| API | `app/api/` | Routers REST, roles, esquemas Pydantic |
| Aplicación | `app/application/` | Casos de uso, esquemas de exportación versionados |
| Dominio | `app/domain/` | Ratios, tarifa plana, *split billing*, horas (sin dependencias externas) |
| Infraestructura | `app/infrastructure/` | Modelo 3FN, repositorios, generador CSV/JSON, base de datos |

Pruebas de arquitectura en `tests/test_architecture.py`. Documentación generada en `docs/`.
