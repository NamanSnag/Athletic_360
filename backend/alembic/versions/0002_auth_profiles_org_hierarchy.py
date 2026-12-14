"""Auth, profiles, organization hierarchy, and audit tables with base seeds.

Revision ID: 0002_auth_profiles_org_hierarchy
Revises: 0001_initial_sports_foundation
Create Date: 2026-12-11 00:00:00+00:00
"""

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op
from app.core.seed_data import INDIA_STATES, ORGANIZATION_TYPES, ROLES, parse_uuid

revision: str = "0002_auth_profiles_org_hierarchy"
down_revision: str | Sequence[str] | None = "0001_initial_sports_foundation"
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
    op.create_table(
        "users",
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("is_email_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        *_base_columns(),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "account_credentials",
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("password_updated_at", sa.DateTime(timezone=True), nullable=False),
        *_base_columns(),
        sa.UniqueConstraint("user_id"),
    )

    op.create_table(
        "verification_tokens",
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("purpose", sa.String(length=40), nullable=False),
        sa.Column("challenge_token_hash", sa.String(length=64), nullable=False),
        sa.Column("otp_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        *_base_columns(),
    )
    op.create_index("ix_verification_tokens_user_id", "verification_tokens", ["user_id"])
    op.create_index(
        "ix_verification_tokens_challenge_token_hash",
        "verification_tokens",
        ["challenge_token_hash"],
        unique=True,
    )

    op.create_table(
        "sessions",
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("family_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("refresh_token_hash", sa.String(length=64), nullable=False),
        sa.Column("client_type", sa.String(length=20), nullable=False, server_default="web"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replaced_by_session_id", sa.Uuid(as_uuid=True), nullable=True),
        *_base_columns(),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_index("ix_sessions_family_id", "sessions", ["family_id"])
    op.create_index(
        "ix_sessions_refresh_token_hash",
        "sessions",
        ["refresh_token_hash"],
        unique=True,
    )

    op.create_table(
        "states",
        sa.Column("country_code", sa.String(length=10), nullable=False, server_default="IN"),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        *_base_columns(),
    )
    op.create_index("ix_states_code", "states", ["code"], unique=True)

    op.create_table(
        "organization_types",
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("hierarchy_rank", sa.Integer(), nullable=False),
        sa.Column("approver_type_code", sa.String(length=30), nullable=True),
        *_base_columns(),
    )
    op.create_index("ix_organization_types_code", "organization_types", ["code"], unique=True)

    op.create_table(
        "organizations",
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column(
            "org_type_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("organization_types.id"),
            nullable=False,
        ),
        sa.Column("sport_id", sa.Uuid(as_uuid=True), sa.ForeignKey("sports.id"), nullable=False),
        sa.Column("state_id", sa.Uuid(as_uuid=True), sa.ForeignKey("states.id"), nullable=True),
        sa.Column(
            "parent_org_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=True,
        ),
        sa.Column("registration_number", sa.String(length=80), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("contact_email", sa.String(length=255), nullable=False),
        sa.Column("contact_phone", sa.String(length=30), nullable=True),
        sa.Column(
            "verification_status",
            sa.String(length=20),
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "created_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "reviewed_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        *_base_columns(),
    )
    op.create_index("ix_organizations_state_id", "organizations", ["state_id"])
    op.create_index("ix_organizations_parent_org_id", "organizations", ["parent_org_id"])
    op.create_index(
        "ix_organizations_verification_status",
        "organizations",
        ["verification_status"],
    )
    op.create_index(
        "ix_organizations_created_by_user_id",
        "organizations",
        ["created_by_user_id"],
    )

    op.create_table(
        "roles",
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("scope_type", sa.String(length=30), nullable=False),
        *_base_columns(),
    )
    op.create_index("ix_roles_code", "roles", ["code"], unique=True)

    op.create_table(
        "user_role_assignments",
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "role_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("roles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "organization_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        *_base_columns(),
    )
    op.create_index("ix_user_role_assignments_user_id", "user_role_assignments", ["user_id"])
    op.create_index(
        "ix_user_role_assignments_organization_id",
        "user_role_assignments",
        ["organization_id"],
    )

    op.create_table(
        "athlete_profiles",
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sport_id", sa.Uuid(as_uuid=True), sa.ForeignKey("sports.id"), nullable=False),
        sa.Column("full_name", sa.String(length=140), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=False),
        sa.Column("gender", sa.String(length=20), nullable=False),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("height_cm", sa.Float(), nullable=False),
        sa.Column("weight_kg", sa.Float(), nullable=False),
        sa.Column("dominant_side", sa.String(length=20), nullable=False),
        sa.Column("playing_positions", sa.JSON(), nullable=False),
        sa.Column("primary_position", sa.String(length=20), nullable=False),
        sa.Column("jersey_number", sa.Integer(), nullable=True),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("is_minor", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("guardian_name", sa.String(length=140), nullable=True),
        sa.Column("guardian_consent", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("state_id", sa.Uuid(as_uuid=True), sa.ForeignKey("states.id"), nullable=False),
        sa.Column(
            "approver_org_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=True,
        ),
        sa.Column(
            "verification_status",
            sa.String(length=20),
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "reviewed_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        *_base_columns(),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index("ix_athlete_profiles_approver_org_id", "athlete_profiles", ["approver_org_id"])
    op.create_index(
        "ix_athlete_profiles_verification_status",
        "athlete_profiles",
        ["verification_status"],
    )

    op.create_table(
        "coach_profiles",
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sport_id", sa.Uuid(as_uuid=True), sa.ForeignKey("sports.id"), nullable=False),
        sa.Column("full_name", sa.String(length=140), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("experience_years", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("certifications", sa.Text(), nullable=True),
        sa.Column("specialization", sa.String(length=140), nullable=True),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("state_id", sa.Uuid(as_uuid=True), sa.ForeignKey("states.id"), nullable=False),
        sa.Column(
            "approver_org_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=True,
        ),
        sa.Column(
            "verification_status",
            sa.String(length=20),
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "reviewed_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        *_base_columns(),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index("ix_coach_profiles_approver_org_id", "coach_profiles", ["approver_org_id"])
    op.create_index(
        "ix_coach_profiles_verification_status",
        "coach_profiles",
        ["verification_status"],
    )

    op.create_table(
        "verification_decisions",
        sa.Column("target_type", sa.String(length=30), nullable=False),
        sa.Column("target_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column(
            "actor_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "actor_org_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=True,
        ),
        sa.Column("decision", sa.String(length=20), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        *_base_columns(),
    )
    op.create_index(
        "ix_verification_decisions_target_type",
        "verification_decisions",
        ["target_type"],
    )
    op.create_index("ix_verification_decisions_target_id", "verification_decisions", ["target_id"])

    op.create_table(
        "audit_logs",
        sa.Column("actor_user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("actor_pseudonym", sa.String(length=64), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("resource_type", sa.String(length=50), nullable=False),
        sa.Column("resource_id", sa.String(length=64), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        *_base_columns(),
    )
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])

    now = datetime.now(UTC)
    states_table = sa.table(
        "states",
        sa.column("id", sa.Uuid(as_uuid=True)),
        sa.column("country_code", sa.String()),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
        sa.column("deleted_at", sa.DateTime(timezone=True)),
        sa.column("is_deleted", sa.Boolean()),
    )
    op.bulk_insert(
        states_table,
        [
            {
                "id": parse_uuid(sid),
                "country_code": "IN",
                "code": code,
                "name": name,
                "created_at": now,
                "updated_at": now,
                "deleted_at": None,
                "is_deleted": False,
            }
            for sid, code, name in INDIA_STATES
        ],
    )

    org_types_table = sa.table(
        "organization_types",
        sa.column("id", sa.Uuid(as_uuid=True)),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("hierarchy_rank", sa.Integer()),
        sa.column("approver_type_code", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
        sa.column("deleted_at", sa.DateTime(timezone=True)),
        sa.column("is_deleted", sa.Boolean()),
    )
    op.bulk_insert(
        org_types_table,
        [
            {
                "id": parse_uuid(oid),
                "code": code,
                "name": name,
                "hierarchy_rank": rank,
                "approver_type_code": approver_code,
                "created_at": now,
                "updated_at": now,
                "deleted_at": None,
                "is_deleted": False,
            }
            for oid, code, name, rank, approver_code in ORGANIZATION_TYPES
        ],
    )

    roles_table = sa.table(
        "roles",
        sa.column("id", sa.Uuid(as_uuid=True)),
        sa.column("code", sa.String()),
        sa.column("name", sa.String()),
        sa.column("scope_type", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
        sa.column("deleted_at", sa.DateTime(timezone=True)),
        sa.column("is_deleted", sa.Boolean()),
    )
    op.bulk_insert(
        roles_table,
        [
            {
                "id": parse_uuid(rid),
                "code": code,
                "name": name,
                "scope_type": scope_type,
                "created_at": now,
                "updated_at": now,
                "deleted_at": None,
                "is_deleted": False,
            }
            for rid, code, name, scope_type in ROLES
        ],
    )


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("verification_decisions")
    op.drop_table("coach_profiles")
    op.drop_table("athlete_profiles")
    op.drop_table("user_role_assignments")
    op.drop_table("roles")
    op.drop_table("organizations")
    op.drop_table("organization_types")
    op.drop_table("states")
    op.drop_table("sessions")
    op.drop_table("verification_tokens")
    op.drop_table("account_credentials")
    op.drop_table("users")
