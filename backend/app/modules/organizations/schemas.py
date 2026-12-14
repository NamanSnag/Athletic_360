"""Strict Pydantic schemas for states, organization types, and verified directory."""

import uuid

from app.core.schemas import StrictBaseSchema


class StateSummary(StrictBaseSchema):
    """State/UT dropdown item."""

    id: uuid.UUID
    country_code: str
    code: str
    name: str


class OrganizationTypeSummary(StrictBaseSchema):
    """Configurable organization hierarchy level."""

    id: uuid.UUID
    code: str
    name: str
    hierarchy_rank: int
    approver_type_code: str | None = None


class OrganizationDirectoryItem(StrictBaseSchema):
    """Verified organization available in approver and parent dropdowns."""

    id: uuid.UUID
    name: str
    org_type_code: str
    org_type_name: str
    hierarchy_rank: int
    state_id: uuid.UUID | None = None
    state_name: str | None = None
    parent_org_id: uuid.UUID | None = None
    city: str | None = None
    verification_status: str
