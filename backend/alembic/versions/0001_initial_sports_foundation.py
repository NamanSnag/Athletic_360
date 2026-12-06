"""Initial sports foundation table and Rollball seed.

Revision ID: 0001_initial_sports_foundation
Revises:
Create Date: 2026-12-07 00:00:00+00:00
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial_sports_foundation"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sports",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "rule_version",
            sa.String(length=50),
            nullable=False,
            server_default="pending-signoff",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_sports_code", "sports", ["code"], unique=True)

    now = datetime.now(UTC)
    sports_table = sa.table(
        "sports",
        sa.column("id", sa.Uuid(as_uuid=True)),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("is_active", sa.Boolean()),
        sa.column("rule_version", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
        sa.column("deleted_at", sa.DateTime(timezone=True)),
        sa.column("is_deleted", sa.Boolean()),
    )
    op.bulk_insert(
        sports_table,
        [
            {
                "id": uuid.UUID("11111111-1111-1111-1111-111111111111"),
                "code": "rollball",
                "name": "Rollball",
                "is_active": True,
                "rule_version": "pending-signoff",
                "created_at": now,
                "updated_at": now,
                "deleted_at": None,
                "is_deleted": False,
            }
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_sports_code", table_name="sports")
    op.drop_table("sports")
