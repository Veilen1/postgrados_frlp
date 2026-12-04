"""Track completion and graduation dates for the legajo workflow.

Revision ID: 0006_legajo_lifecycle_dates
Revises: 0005_analitico_document_type
Create Date: 2026-12-04
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006_legajo_lifecycle_dates"
down_revision: str | None = "0005_analitico_document_type"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "legajos",
        sa.Column("fecha_completado", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "legajos",
        sa.Column("fecha_graduacion", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("legajos", "fecha_graduacion")
    op.drop_column("legajos", "fecha_completado")
