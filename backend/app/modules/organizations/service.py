"""Organization directory queries and hierarchy validation."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.organizations.models import Organization, OrganizationType, State
from app.modules.organizations.schemas import (
    OrganizationDirectoryItem,
    OrganizationTypeSummary,
    StateSummary,
)
from app.modules.sports_engine.models import Sport


def list_states(db: Session) -> list[StateSummary]:
    """Return all active states ordered alphabetically."""
    rows = db.scalars(
        select(State).where(State.is_deleted.is_(False)).order_by(State.name.asc())
    ).all()
    return [StateSummary.model_validate(row) for row in rows]


def list_organization_types(db: Session) -> list[OrganizationTypeSummary]:
    """Return selectable organization hierarchy levels ordered top-to-bottom."""
    rows = db.scalars(
        select(OrganizationType)
        .where(
            OrganizationType.is_deleted.is_(False),
            OrganizationType.code != "international",
        )
        .order_by(OrganizationType.hierarchy_rank.asc())
    ).all()
    return [OrganizationTypeSummary.model_validate(row) for row in rows]


def list_verified_organizations(
    db: Session,
    *,
    state_id: uuid.UUID | None = None,
    level: str | None = None,
    parent_org_id: uuid.UUID | None = None,
    limit: int = 200,
) -> list[OrganizationDirectoryItem]:
    """Return verified organizations filtered by state, hierarchy level, or parent."""
    stmt = (
        select(Organization, OrganizationType, State)
        .join(OrganizationType, Organization.org_type_id == OrganizationType.id)
        .outerjoin(State, Organization.state_id == State.id)
        .where(
            Organization.is_deleted.is_(False),
            Organization.verification_status == "verified",
        )
        .order_by(OrganizationType.hierarchy_rank.asc(), Organization.name.asc())
        .limit(max(1, min(limit, 200)))
    )
    if state_id is not None:
        stmt = stmt.where(Organization.state_id == state_id)
    if level is not None:
        stmt = stmt.where(OrganizationType.code == level.strip().lower())
    if parent_org_id is not None:
        stmt = stmt.where(Organization.parent_org_id == parent_org_id)

    rows = db.execute(stmt).all()
    return [
        OrganizationDirectoryItem(
            id=org.id,
            name=org.name,
            org_type_code=org_type.code,
            org_type_name=org_type.name,
            hierarchy_rank=org_type.hierarchy_rank,
            state_id=org.state_id,
            state_name=state.name if state else None,
            parent_org_id=org.parent_org_id,
            city=org.city,
            verification_status=org.verification_status,
        )
        for org, org_type, state in rows
    ]


def get_default_rollball_sport(db: Session) -> Sport:
    """Return active Rollball sport record (or first active sport)."""
    sport = db.scalar(
        select(Sport).where(
            Sport.code == "rollball",
            Sport.is_deleted.is_(False),
            Sport.is_active.is_(True),
        )
    )
    if sport is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Active Rollball sport configuration is missing.",
        )
    return sport


def validate_org_hierarchy_selection(
    db: Session,
    *,
    org_type_code: str,
    state_id: uuid.UUID | None,
    parent_org_id: uuid.UUID | None,
) -> tuple[OrganizationType, State | None, Organization | None]:
    """Validate organization level, required state, and hierarchical approver parent."""
    org_type = db.scalar(
        select(OrganizationType).where(
            OrganizationType.code == org_type_code,
            OrganizationType.is_deleted.is_(False),
        )
    )
    if org_type is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Unsupported organization level: {org_type_code}.",
        )
    if org_type.code == "international":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="International Federation is managed by Super Admin and cannot be registered.",
        )

    state: State | None = None
    if org_type.code in {"club", "district", "state"}:
        if state_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"State is required for {org_type.name} organizations.",
            )
        state = db.scalar(select(State).where(State.id == state_id, State.is_deleted.is_(False)))
        if state is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Selected state does not exist.",
            )
    elif state_id is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"{org_type.name} organizations cannot be scoped to a single State.",
        )

    expected_parent_code = org_type.approver_type_code
    if expected_parent_code is None:
        if parent_org_id is not None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"{org_type.name} organizations report directly to Super Admin (no parent).",
            )
        return org_type, state, None

    # Find eligible verified parent organizations in the expected upper tier.
    eligible_stmt = (
        select(Organization)
        .join(OrganizationType, Organization.org_type_id == OrganizationType.id)
        .where(
            Organization.is_deleted.is_(False),
            Organization.verification_status == "verified",
            OrganizationType.code == expected_parent_code,
        )
    )
    if expected_parent_code == "state" and state is not None:
        eligible_stmt = eligible_stmt.where(Organization.state_id == state.id)
    eligible_parents = list(db.scalars(eligible_stmt).all())

    if parent_org_id is None:
        if eligible_parents:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Select a verified {expected_parent_code.title()} approver organization.",
            )
        # Day-1 bootstrap: no verified upper-tier org exists yet -> routes to Super Admin.
        return org_type, state, None

    parent_row = db.execute(
        select(Organization, OrganizationType)
        .join(OrganizationType, Organization.org_type_id == OrganizationType.id)
        .where(
            Organization.id == parent_org_id,
            Organization.is_deleted.is_(False),
            Organization.verification_status == "verified",
        )
    ).first()
    if parent_row is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Selected parent organization was not found or is not verified yet.",
        )

    parent_org, parent_type = parent_row
    if parent_type.code != expected_parent_code:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                f"A {org_type.name} must be approved by a {expected_parent_code.title()} "
                f"organization, not {parent_type.name}."
            ),
        )
    if expected_parent_code == "state" and state is not None and parent_org.state_id != state.id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Club/District must belong to the same State as its approving State body.",
        )

    return org_type, state, parent_org


def validate_member_approver_org(
    db: Session,
    *,
    state_id: uuid.UUID,
    approver_org_id: uuid.UUID | None,
) -> tuple[State, Organization | None]:
    """Validate State and verified Club/Association approver selection for Player/Coach."""
    state = db.scalar(select(State).where(State.id == state_id, State.is_deleted.is_(False)))
    if state is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Selected state does not exist.",
        )

    state_orgs = list(
        db.scalars(
            select(Organization)
            .join(OrganizationType, Organization.org_type_id == OrganizationType.id)
            .where(
                Organization.is_deleted.is_(False),
                Organization.verification_status == "verified",
                Organization.state_id == state.id,
                OrganizationType.code.in_(("club", "district", "state")),
            )
        ).all()
    )

    if approver_org_id is None:
        if state_orgs:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Please select your Club or Association from the dropdown.",
            )
        # Day-1 bootstrap: no verified org in this state yet -> routes to Super Admin.
        return state, None

    org_row = db.execute(
        select(Organization, OrganizationType)
        .join(OrganizationType, Organization.org_type_id == OrganizationType.id)
        .where(
            Organization.id == approver_org_id,
            Organization.is_deleted.is_(False),
            Organization.verification_status == "verified",
        )
    ).first()
    if org_row is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Selected approver organization is missing or not verified yet.",
        )

    org, org_type = org_row
    if org_type.code not in {"club", "district", "state"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "Players and coaches must select a Club, District, or "
                "State Association approver."
            ),
        )
    if org.state_id != state.id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Selected Club/Association does not belong to the chosen State.",
        )
    return state, org
