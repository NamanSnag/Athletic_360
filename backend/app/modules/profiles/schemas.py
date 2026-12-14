"""Strict Pydantic schemas for Player, Coach, Association onboarding & Approvals."""

import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.core.schemas import StrictBaseSchema
from app.modules.auth.schemas import ValidEmail, optional_stripped, stripped_min

DominantSide = Literal["lefty", "righty", "ambidextrous"]
RollballPosition = Literal["forward", "goalie", "defender", "snatcher"]
GenderChoice = Literal["male", "female", "other"]
OrgLevelCode = Literal["club", "district", "state", "national"]
VerificationStatus = Literal["pending", "verified", "rejected"]


def compute_age_years(dob: date, on_date: date | None = None) -> int:
    """Compute exact age in full years on `on_date` (defaults to today)."""
    today = on_date or date.today()
    years = today.year - dob.year
    if (today.month, today.day) < (dob.month, dob.day):
        years -= 1
    return years


class PlayerProfileUpsertRequest(StrictBaseSchema):
    """Player onboarding payload including Rollball specs and approver dropdowns."""

    full_name: Annotated[str, stripped_min(2, 140)]
    date_of_birth: date
    gender: GenderChoice
    phone: Annotated[str | None, optional_stripped(7, 30)] = None
    height_cm: float = Field(ge=80.0, le=250.0)
    weight_kg: float = Field(ge=20.0, le=200.0)
    dominant_side: DominantSide
    playing_positions: list[RollballPosition] = Field(min_length=1, max_length=4)
    primary_position: RollballPosition
    jersey_number: int | None = Field(default=None, ge=0, le=99)
    bio: Annotated[str | None, optional_stripped(1, 1000)] = None
    guardian_name: Annotated[str | None, optional_stripped(2, 140)] = None
    guardian_consent: bool = False
    state_id: uuid.UUID
    approver_org_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _validate_player_rules(self) -> "PlayerProfileUpsertRequest":
        deduped: list[RollballPosition] = []
        for pos in self.playing_positions:
            if pos not in deduped:
                deduped.append(pos)
        self.playing_positions = deduped
        if self.primary_position not in self.playing_positions:
            raise ValueError("primary_position must be included in playing_positions.")

        today = date.today()
        if self.date_of_birth >= today:
            raise ValueError("date_of_birth must be in the past.")
        age = compute_age_years(self.date_of_birth, today)
        if age < 5 or age > 100:
            raise ValueError("Player age must be between 5 and 100 years.")
        if age < 18:
            if not self.guardian_name or len(self.guardian_name.strip()) < 2:
                raise ValueError("Guardian name is required for athletes under 18.")
            if not self.guardian_consent:
                raise ValueError("Guardian consent is required for athletes under 18.")
        return self


class CoachProfileUpsertRequest(StrictBaseSchema):
    """Coach onboarding payload with state & club/association approver."""

    full_name: Annotated[str, stripped_min(2, 140)]
    date_of_birth: date | None = None
    phone: Annotated[str | None, optional_stripped(7, 30)] = None
    experience_years: int = Field(ge=0, le=70)
    certifications: Annotated[str | None, optional_stripped(1, 1000)] = None
    specialization: Annotated[str | None, optional_stripped(1, 140)] = None
    bio: Annotated[str | None, optional_stripped(1, 1000)] = None
    state_id: uuid.UUID
    approver_org_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _validate_dob(self) -> "CoachProfileUpsertRequest":
        if self.date_of_birth is not None:
            age = compute_age_years(self.date_of_birth)
            if age < 16 or age > 100:
                raise ValueError("Coach age must be between 16 and 100 years.")
        return self


class AssociationSubmitRequest(StrictBaseSchema):
    """Association / Club registration payload routed via governance hierarchy."""

    name: Annotated[str, stripped_min(2, 160)]
    org_type_code: OrgLevelCode
    state_id: uuid.UUID | None = None
    parent_org_id: uuid.UUID | None = None
    registration_number: Annotated[str | None, optional_stripped(1, 80)] = None
    city: Annotated[str | None, optional_stripped(1, 100)] = None
    contact_email: ValidEmail
    contact_phone: Annotated[str | None, optional_stripped(7, 30)] = None


class PlayerProfileResponse(StrictBaseSchema):
    """Player profile details with approver and verification state."""

    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    date_of_birth: date
    gender: str
    phone: str | None = None
    height_cm: float
    weight_kg: float
    dominant_side: str
    playing_positions: list[str]
    primary_position: str
    jersey_number: int | None = None
    bio: str | None = None
    is_minor: bool
    guardian_name: str | None = None
    guardian_consent: bool
    state_id: uuid.UUID
    state_name: str
    approver_org_id: uuid.UUID | None = None
    approver_label: str
    verification_status: VerificationStatus
    rejection_reason: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime


class CoachProfileResponse(StrictBaseSchema):
    """Coach profile details with approver and verification state."""

    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    date_of_birth: date | None = None
    phone: str | None = None
    experience_years: int
    certifications: str | None = None
    specialization: str | None = None
    bio: str | None = None
    state_id: uuid.UUID
    state_name: str
    approver_org_id: uuid.UUID | None = None
    approver_label: str
    verification_status: VerificationStatus
    rejection_reason: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime


class OrganizationSubmissionResponse(StrictBaseSchema):
    """Submitted organization with hierarchical approver routing info."""

    id: uuid.UUID
    name: str
    org_type_code: str
    org_type_name: str
    state_id: uuid.UUID | None = None
    state_name: str | None = None
    parent_org_id: uuid.UUID | None = None
    approver_label: str
    registration_number: str | None = None
    city: str | None = None
    contact_email: str
    contact_phone: str | None = None
    verification_status: VerificationStatus
    rejection_reason: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime


class MyProfilesResponse(StrictBaseSchema):
    """Aggregate of the authenticated user's profile and organization submissions."""

    player_profile: PlayerProfileResponse | None = None
    coach_profile: CoachProfileResponse | None = None
    organizations: list[OrganizationSubmissionResponse]


class ApprovalQueueResponse(StrictBaseSchema):
    """Scoped approval queue for verified org admins and Super Admin."""

    organizations: list[OrganizationSubmissionResponse]
    players: list[PlayerProfileResponse]
    coaches: list[CoachProfileResponse]


class ApprovalDecisionRequest(StrictBaseSchema):
    """Approve or reject a pending organization or profile submission."""

    decision: Literal["approved", "rejected"]
    reason: Annotated[str | None, optional_stripped(1, 500)] = None

    @model_validator(mode="after")
    def _validate_reason(self) -> "ApprovalDecisionRequest":
        if self.decision == "rejected" and (not self.reason or len(self.reason) < 3):
            raise ValueError("A rejection reason (at least 3 characters) is required.")
        return self


class ApprovalDecisionResponse(StrictBaseSchema):
    """Outcome of an approval/rejection action."""

    target_type: Literal["organization", "player", "coach"]
    target_id: uuid.UUID
    verification_status: VerificationStatus
    reason: str | None = None
    reviewed_at: datetime
