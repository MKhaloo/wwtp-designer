from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.api.routes import admin, auth, projects, revisions, standards
from app.core.bootstrap import ensure_bootstrap_admin
from app.core.config import settings
from app.core.database import Base, engine
from app.core.schema_migrations import ensure_schema
from app.services.flowsheet_templates import UNIT_CATALOG
from app.services.network_templates import NETWORK_UNIT_CATALOG


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Never destroy user data during application startup. Destructive resets
    # belong only in an isolated test fixture.
    ensure_schema()
    ensure_bootstrap_admin()
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "wwtp-designer-api"}


@app.get("/ready")
def readiness() -> dict:
    """Report database connectivity and ORM schema readiness."""

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        missing_tables = sorted(set(Base.metadata.tables) - tables)
        missing_columns: dict[str, list[str]] = {}
        for table_name, table in Base.metadata.tables.items():
            if table_name not in tables:
                continue
            actual = {column["name"] for column in inspector.get_columns(table_name)}
            missing = sorted(set(table.columns.keys()) - actual)
            if missing:
                missing_columns[table_name] = missing
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc

    if missing_tables or missing_columns:
        raise HTTPException(
            status_code=503,
            detail={"message": "Database schema is not ready", "tables": missing_tables, "columns": missing_columns},
        )
    return {"status": "ready", "database": "ok", "schema": "ok"}


@app.get(f"{settings.api_prefix}/unit-catalog")
def unit_catalog() -> list[dict]:
    return UNIT_CATALOG


@app.get(f"{settings.api_prefix}/network-unit-catalog")
def network_unit_catalog() -> list[dict]:
    return NETWORK_UNIT_CATALOG


app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(admin.router, prefix=settings.api_prefix)
app.include_router(standards.router, prefix=settings.api_prefix)
app.include_router(projects.router, prefix=settings.api_prefix)

app.include_router(revisions.router, prefix=settings.api_prefix)
