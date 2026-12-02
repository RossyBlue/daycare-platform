import os

# Motor de base de datos: PostgreSQL (compromiso del proyecto, OE2). Se inicia con `docker compose up -d db`.
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://daycare:daycare@localhost:5432/daycare")
