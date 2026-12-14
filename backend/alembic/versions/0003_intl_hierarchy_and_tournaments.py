"""Align national->super_admin hierarchy and add international tournaments table."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_intl_tournaments"
down_revision: str | None = "0002_auth_profiles_org_hierarchy"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _base_columns() -> list[sa.Column]:
    return [
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
    ]


def upgrade() -> None:
    op.execute(
        sa.text(
            "UPDATE organization_types "
            "SET name = 'National Federation', approver_type_code = NULL "
            "WHERE code = 'national'"
        )
    )
    op.execute(
        sa.text(
            "UPDATE organization_types "
            "SET name = 'State Federation' "
            "WHERE code = 'state'"
        )
    )

    op.create_table(
        "tournaments",
        sa.Column(
            "sport_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("sports.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "created_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("level", sa.String(length=30), nullable=False, server_default="international"),
        sa.Column("host_location", sa.String(length=180), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("registration_deadline", sa.Date(), nullable=True),
        sa.Column("description", sa.String(length=1000), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="draft"),
        *_base_columns(),
    )
    op.create_index("ix_tournaments_sport_id", "tournaments", ["sport_id"])
    op.create_index("ix_tournaments_level", "tournaments", ["level"])
    op.create_index("ix_tournaments_status", "tournaments", ["status"])


def downgrade() -> None:
    op.drop_index("ix_tournaments_status", table_name="tournaments")
    op.drop_index("ix_tournaments_level", table_name="tournaments")
    op.drop_index("ix_tournaments_sport_id", table_name="tournaments")
    op.drop_table("tournaments")

    op.execute(
        sa.text(
            "UPDATE organization_types "
            "SET name = 'State Association' "
            "WHERE code = 'state'"
        )
    )
    op.execute(
        sa.text(
            "UPDATE organization_types "
            "SET name = 'National Association', approver_type_code = 'international' "
            "WHERE code = 'national'"
        )
    )
