"""Onboarding profile and hierarchical approval API routes."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.models import User
from app.modules.authz.dependencies import get_current_user
from app.modules.profiles.schemas import (
    ApprovalDecisionRequest,
    ApprovalDecisionResponse,
    ApprovalQueueResponse,
    AssociationSubmitRequest,
    CoachProfileResponse,
    CoachProfileUpsertRequest,
    MyProfilesResponse,
    OrganizationSubmissionResponse,
    PlayerProfileResponse,
    PlayerProfileUpsertRequest,
)
from app.modules.profiles.service import (
    decide_organization,
    decide_profile,
    get_approval_queue,
    get_my_profiles,
    resubmit_association,
    submit_association,
    upsert_coach_profile,
    upsert_player_profile,
)

profiles_router = APIRouter(prefix="/profiles", tags=["profiles"])
approvals_router = APIRouter(prefix="/approvals", tags=["approvals"])


@profiles_router.get("/me", response_model=MyProfilesResponse)
def read_my_profiles(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> MyProfilesResponse:
    """Return authenticated user's onboarding profiles and verification status."""
    return get_my_profiles(db, user=current_user)


@profiles_router.put("/player", response_model=PlayerProfileResponse)
def save_player_profile(
    payload: PlayerProfileUpsertRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> PlayerProfileResponse:
    """Create or update Rollball player profile and assign approver org."""
    return upsert_player_profile(db, user=current_user, payload=payload)


@profiles_router.put("/coach", response_model=CoachProfileResponse)
def save_coach_profile(
    payload: CoachProfileUpsertRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> CoachProfileResponse:
    """Create or update coach profile and assign approver org."""
    return upsert_coach_profile(db, user=current_user, payload=payload)


@profiles_router.post(
    "/association",
    response_model=OrganizationSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_association_submission(
    payload: AssociationSubmitRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> OrganizationSubmissionResponse:
    """Submit a Club/District/State/National/International body for hierarchy approval."""
    return submit_association(db, user=current_user, payload=payload)


@profiles_router.put("/association/{org_id}", response_model=OrganizationSubmissionResponse)
def update_association_submission(
    org_id: uuid.UUID,
    payload: AssociationSubmitRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> OrganizationSubmissionResponse:
    """Update and resubmit a pending or rejected organization application."""
    return resubmit_association(db, user=current_user, org_id=org_id, payload=payload)


@approvals_router.get("/queue", response_model=ApprovalQueueResponse)
def read_approval_queue(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    status_filter: Literal["pending", "verified", "rejected"] = Query(default="pending"),
) -> ApprovalQueueResponse:
    """List organizations, players, and coaches awaiting approval in caller's scope."""
    return get_approval_queue(db, user=current_user, status_filter=status_filter)


@approvals_router.post(
    "/organizations/{org_id}/decision",
    response_model=ApprovalDecisionResponse,
)
def review_organization(
    org_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ApprovalDecisionResponse:
    """Approve or reject a subordinate organization application."""
    return decide_organization(db, user=current_user, org_id=org_id, payload=payload)


@approvals_router.post(
    "/profiles/{profile_type}/{profile_id}/decision",
    response_model=ApprovalDecisionResponse,
)
def review_profile(
    profile_type: Literal["player", "coach"],
    profile_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ApprovalDecisionResponse:
    """Approve or reject a pending Player or Coach profile."""
    return decide_profile(
        db,
        user=current_user,
        profile_type=profile_type,
        profile_id=profile_id,
        payload=payload,
    )
