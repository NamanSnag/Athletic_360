"""Public/authenticated directory routes for States, Org Levels, and Verified Orgs."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.organizations.schemas import (
    OrganizationDirectoryItem,
    OrganizationTypeSummary,
    StateSummary,
)
from app.modules.organizations.service import (
    list_organization_types,
    list_states,
    list_verified_organizations,
)

router = APIRouter(prefix="/directory", tags=["directory"])


@router.get("/states", response_model=list[StateSummary])
def get_states(db: Annotated[Session, Depends(get_db)]) -> list[StateSummary]:
    """List seeded states for onboarding and association dropdowns."""
    return list_states(db)


@router.get("/organization-types", response_model=list[OrganizationTypeSummary])
def get_organization_types(
    db: Annotated[Session, Depends(get_db)],
) -> list[OrganizationTypeSummary]:
    """List configurable organization hierarchy levels."""
    return list_organization_types(db)


@router.get("/organizations", response_model=list[OrganizationDirectoryItem])
def get_organizations(
    db: Annotated[Session, Depends(get_db)],
    state_id: Annotated[uuid.UUID | None, Query()] = None,
    level: Annotated[str | None, Query()] = None,
    parent_org_id: Annotated[uuid.UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 200,
) -> list[OrganizationDirectoryItem]:
    """List verified organizations filtered by state, hierarchy level, or parent org."""
    return list_verified_organizations(
        db,
        state_id=state_id,
        level=level,
        parent_org_id=parent_org_id,
        limit=limit,
    )
