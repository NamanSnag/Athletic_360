"""RBAC role queries and hierarchical organization subtree authorization."""

import uuid
from dataclasses import dataclass

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.authz.models import Role, UserRoleAssignment
from app.modules.organizations.models import Organization, OrganizationType

ROLE_SUPER_ADMIN = "super_admin"
ROLE_FEDERATION_ADMIN = "federation_admin"
ROLE_ASSOCIATION_ADMIN = "association_admin"
ROLE_CLUB_ADMIN = "club_admin"
ROLE_PLAYER = "player"
ROLE_COACH = "coach"

ORG_ADMIN_ROLES = frozenset({ROLE_FEDERATION_ADMIN, ROLE_ASSOCIATION_ADMIN, ROLE_CLUB_ADMIN})


@dataclass(frozen=True)
class UserRoleInfo:
    """Resolved active role assignment for a user."""

    role_code: str
    role_name: str
    organization_id: uuid.UUID | None
    organization_name: str | None
    organization_level: str | None


def get_user_roles(db: Session, user_id: uuid.UUID) -> list[UserRoleInfo]:
    """Return all active role assignments for the user."""
    stmt = (
        select(
            Role.code,
            Role.name,
            UserRoleAssignment.organization_id,
            Organization.name,
            OrganizationType.code,
        )
        .join(Role, UserRoleAssignment.role_id == Role.id)
        .outerjoin(Organization, UserRoleAssignment.organization_id == Organization.id)
        .outerjoin(OrganizationType, Organization.org_type_id == OrganizationType.id)
        .where(
            UserRoleAssignment.user_id == user_id,
            UserRoleAssignment.is_active.is_(True),
            UserRoleAssignment.is_deleted.is_(False),
            Role.is_deleted.is_(False),
        )
    )
    rows = db.execute(stmt).all()
    return [
        UserRoleInfo(
            role_code=row[0],
            role_name=row[1],
            organization_id=row[2],
            organization_name=row[3],
            organization_level=row[4],
        )
        for row in rows
    ]


def is_super_admin(db: Session, user_id: uuid.UUID) -> bool:
    """Return True if the user holds an active platform-wide super_admin role."""
    stmt = (
        select(UserRoleAssignment.id)
        .join(Role, UserRoleAssignment.role_id == Role.id)
        .where(
            UserRoleAssignment.user_id == user_id,
            UserRoleAssignment.is_active.is_(True),
            UserRoleAssignment.is_deleted.is_(False),
            Role.code == ROLE_SUPER_ADMIN,
        )
        .limit(1)
    )
    return db.scalar(stmt) is not None


def assign_role(
    db: Session,
    *,
    user_id: uuid.UUID,
    role_code: str,
    organization_id: uuid.UUID | None = None,
) -> UserRoleAssignment:
    """Idempotently grant an active role assignment to a user."""
    role = db.scalar(select(Role).where(Role.code == role_code, Role.is_deleted.is_(False)))
    if role is None:
        raise ValueError(f"Unknown role code: {role_code}")

    stmt = select(UserRoleAssignment).where(
        UserRoleAssignment.user_id == user_id,
        UserRoleAssignment.role_id == role.id,
        UserRoleAssignment.is_deleted.is_(False),
    )
    if organization_id is None:
        stmt = stmt.where(UserRoleAssignment.organization_id.is_(None))
    else:
        stmt = stmt.where(UserRoleAssignment.organization_id == organization_id)

    existing = db.scalar(stmt)
    if existing is not None:
        existing.is_active = True
        return existing

    assignment = UserRoleAssignment(
        user_id=user_id,
        role_id=role.id,
        organization_id=organization_id,
        is_active=True,
    )
    db.add(assignment)
    return assignment


def deactivate_user_role(
    db: Session,
    *,
    user_id: uuid.UUID,
    role_code: str,
) -> None:
    """Deactivate active role assignments of `role_code` for a user."""
    role_id = db.scalar(select(Role.id).where(Role.code == role_code, Role.is_deleted.is_(False)))
    if role_id is None:
        return
    db.execute(
        update(UserRoleAssignment)
        .where(
            UserRoleAssignment.user_id == user_id,
            UserRoleAssignment.role_id == role_id,
            UserRoleAssignment.is_active.is_(True),
        )
        .values(is_active=False)
    )


def get_direct_admin_org_ids(db: Session, user_id: uuid.UUID) -> set[uuid.UUID]:
    """Return IDs of verified organizations directly administered by the user."""
    stmt = (
        select(UserRoleAssignment.organization_id)
        .join(Role, UserRoleAssignment.role_id == Role.id)
        .join(Organization, UserRoleAssignment.organization_id == Organization.id)
        .where(
            UserRoleAssignment.user_id == user_id,
            UserRoleAssignment.is_active.is_(True),
            UserRoleAssignment.is_deleted.is_(False),
            Role.code.in_(ORG_ADMIN_ROLES),
            Organization.is_deleted.is_(False),
            Organization.verification_status == "verified",
        )
    )
    return {org_id for org_id in db.scalars(stmt).all() if org_id is not None}


def get_managed_org_subtree(db: Session, user_id: uuid.UUID) -> set[uuid.UUID]:
    """Return verified org IDs and all subordinate org IDs via bounded depth queries."""
    direct_ids = get_direct_admin_org_ids(db, user_id)
    if not direct_ids:
        return set()

    visited: set[uuid.UUID] = set(direct_ids)
    frontier: set[uuid.UUID] = set(direct_ids)
    for _ in range(16):
        if not frontier:
            break
        child_ids = set(
            db.scalars(
                select(Organization.id).where(
                    Organization.parent_org_id.in_(frontier),
                    Organization.is_deleted.is_(False),
                )
            ).all()
        )
        next_frontier = child_ids - visited
        visited.update(next_frontier)
        frontier = next_frontier
    return visited


def resolve_reviewer_authority(
    db: Session,
    *,
    user_id: uuid.UUID,
    approver_org_id: uuid.UUID | None,
) -> tuple[bool, uuid.UUID | None]:
    """Check whether the user can review a target routed to `approver_org_id`.

    Returns (authorized, actor_org_id). Super admins may review any target, including
    unassigned/bootstrap targets (`approver_org_id is None`). Organization admins may
    review targets assigned to their verified organization or verified ancestor chain.
    """
    if is_super_admin(db, user_id):
        return True, None

    if approver_org_id is None:
        return False, None

    direct_ids = get_direct_admin_org_ids(db, user_id)
    if not direct_ids:
        return False, None

    if approver_org_id in direct_ids:
        return True, approver_org_id

    # Walk upward from approver_org_id along verified parent_org_id links in O(depth).
    visited: set[uuid.UUID] = set()
    cursor: uuid.UUID | None = approver_org_id
    for _ in range(16):
        if cursor is None or cursor in visited:
            break
        visited.add(cursor)
        row = db.execute(
            select(Organization.parent_org_id, Organization.verification_status).where(
                Organization.id == cursor,
                Organization.is_deleted.is_(False),
            )
        ).first()
        if row is None:
            break
        parent_id, org_status = row
        if org_status != "verified":
            break
        if parent_id in direct_ids:
            return True, parent_id
        cursor = parent_id

    return False, None


def org_admin_role_for_level(level_code: str) -> str:
    """Map an organization hierarchy level to the corresponding admin role code."""
    if level_code in {"international", "national"}:
        return ROLE_FEDERATION_ADMIN
    if level_code in {"state", "district"}:
        return ROLE_ASSOCIATION_ADMIN
    return ROLE_CLUB_ADMIN
