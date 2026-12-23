"""Safe schema bootstrap for local development.

Production deployments should run Alembic before starting the API. The
compatibility migration below is intentionally additive and exists so that a
v0.1 SQLite database can be opened by v0.2 without data loss.
"""

from sqlalchemy import inspect, text

from app.core.database import Base, engine


ADDITIVE_COLUMNS: dict[str, dict[str, str]] = {
    "projects": {
        "owner_id": "INTEGER REFERENCES users(id)",
        "run_floor_id": "INTEGER",
    },
    "users": {
        "token_version": "INTEGER NOT NULL DEFAULT 0",
    },
    "design_runs": {
        "run_kind": "VARCHAR(20) NOT NULL DEFAULT 'plant'",
        "input_snapshot": "JSON NOT NULL DEFAULT '{}'",
        "graph_snapshot": "JSON NOT NULL DEFAULT '{}'",
        "input_hash": "VARCHAR(64) NOT NULL DEFAULT ''",
    },
    "boq_lines": {"design_run_id": "INTEGER"},
}


def _upgrade_additive_columns() -> None:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    with engine.begin() as connection:
        for table, columns in ADDITIVE_COLUMNS.items():
            if table not in existing_tables:
                continue
            existing_columns = {column["name"] for column in inspector.get_columns(table)}
            for name, ddl in columns.items():
                if name not in existing_columns:
                    # Identifiers are constants owned by this module.
                    connection.execute(text(f'ALTER TABLE "{table}" ADD COLUMN "{name}" {ddl}'))


def ensure_schema() -> None:
    """Create missing tables and non-destructively upgrade legacy SQLite."""

    Base.metadata.create_all(bind=engine)
    _upgrade_additive_columns()
