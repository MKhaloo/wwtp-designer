"""add design-run lineage and BOQ linkage

Revision ID: 20261111_01
Revises:
Create Date: 2026-11-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261111_01"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _column_names(table_name: str) -> set[str]:
    return {column["name"] for column in sa.inspect(op.get_bind()).get_columns(table_name)}


def upgrade() -> None:
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "design_runs" in tables:
        columns = _column_names("design_runs")
        additions = (
            sa.Column("run_kind", sa.String(length=20), nullable=False, server_default="plant"),
            sa.Column("input_snapshot", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
            sa.Column("graph_snapshot", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
            sa.Column("input_hash", sa.String(length=64), nullable=False, server_default=""),
        )
        for column in additions:
            if column.name not in columns:
                op.add_column("design_runs", column)
    if "boq_lines" in tables and "design_run_id" not in _column_names("boq_lines"):
        op.add_column("boq_lines", sa.Column("design_run_id", sa.Integer(), nullable=True))
        if op.get_bind().dialect.name != "sqlite":
            op.create_foreign_key(
                "fk_boq_lines_design_run_id", "boq_lines", "design_runs", ["design_run_id"], ["id"]
            )


def downgrade() -> None:
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "boq_lines" in tables and "design_run_id" in _column_names("boq_lines"):
        if op.get_bind().dialect.name != "sqlite":
            op.drop_constraint("fk_boq_lines_design_run_id", "boq_lines", type_="foreignkey")
        op.drop_column("boq_lines", "design_run_id")
    if "design_runs" in tables:
        for name in ("input_hash", "graph_snapshot", "input_snapshot", "run_kind"):
            if name in _column_names("design_runs"):
                op.drop_column("design_runs", name)
