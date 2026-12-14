"""Profile onboarding, organization submission, and hierarchical approval logic."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Literal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.audit.service import record_audit_event, record_verification_decision
from app.modules.auth.models import User
from app.modules.authz.service import (
    ROLE_COACH,
    ROLE_PLAYER,
    assign_role,
    deactivate_user_role,
    get_direct_admin_org_ids,
    get_managed_org_subtree,
    is_super_admin,
    org_admin_role_for_level,
    resolve_reviewer_authority,
)
from app.modules.organizations.models import Organization, OrganizationType, State
from app.modules.organizations.service import (
    get_default_rollball_sport,
    validate_member_approver_org,
    validate_org_hierarchy_selection,
)
from app.modules.profiles.models import AthleteProfile, CoachProfile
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
    compute_age_years,
)


def determine_profile_state(
    db: Session,
    user_id: uuid.UUID,
) -> tuple[bool, Literal["player", "coach", "association", "super_admin"] | None]:
    """Determine whether the user still needs onboarding and their primary profile type."""
    if is_super_admin(db, user_id):
        return False, "super_admin"

    if (
        db.scalar(
            select(AthleteProfile.id).where(
                AthleteProfile.user_id == user_id,
                AthleteProfile.is_deleted.is_(False),
            )
        )
        is not None
    ):
        return False, "player"

    if (
        db.scalar(
            select(CoachProfile.id).where(
                CoachProfile.user_id == user_id,
                CoachProfile.is_deleted.is_(False),
            )
        )
        is not None
    ):
        return False, "coach"

    if (
        db.scalar(
            select(Organization.id).where(
                Organization.created_by_user_id == user_id,
                Organization.is_deleted.is_(False),
            )
        )
        is not None
    ):
        return False, "association"

    return True, None


def _load_lookup_maps(
    db: Session,
    *,
    state_ids: set[uuid.UUID],
    org_ids: set[uuid.UUID],
    org_type_ids: set[uuid.UUID],
) -> tuple[
    dict[uuid.UUID, str],
    dict[uuid.UUID, OrganizationType],
    dict[uuid.UUID, tuple[str, str]],
]:
    state_map: dict[uuid.UUID, str] = {}
    if state_ids:
        for sid, name in db.execute(select(State.id, State.name).where(State.id.in_(state_ids))):
            state_map[sid] = name

    org_type_map: dict[uuid.UUID, OrganizationType] = {}
    if org_type_ids:
        for otype in db.scalars(
            select(OrganizationType).where(OrganizationType.id.in_(org_type_ids))
        ):
            org_type_map[otype.id] = otype

    approver_map: dict[uuid.UUID, tuple[str, str]] = {}
    if org_ids:
        rows = db.execute(
            select(Organization.id, Organization.name, OrganizationType.name)
            .join(OrganizationType, Organization.org_type_id == OrganizationType.id)
            .where(Organization.id.in_(org_ids))
        ).all()
        for oid, oname, tname in rows:
            approver_map[oid] = (oname, tname)

    return state_map, org_type_map, approver_map


def _format_approver_label(
    approver_map: dict[uuid.UUID, tuple[str, str]],
    *,
    approver_org_id: uuid.UUID | None,
    expected_tier_hint: str | None = None,
) -> str:
    if approver_org_id is None:
        if expected_tier_hint:
            return f"Platform Super Admin ({expected_tier_hint} bootstrap)"
        return "Platform Super Admin"
    entry = approver_map.get(approver_org_id)
    if entry is None:
        return "Assigned Organization"
    return f"{entry[0]} ({entry[1]})"


def _hydrate_players(
    db: Session,
    players: Sequence[AthleteProfile],
    *,
    state_map: dict[uuid.UUID, str] | None = None,
    approver_map: dict[uuid.UUID, tuple[str, str]] | None = None,
) -> list[PlayerProfileResponse]:
    if not players:
        return []
    if state_map is None or approver_map is None:
        state_ids = {p.state_id for p in players}
        org_ids = {p.approver_org_id for p in players if p.approver_org_id is not None}
        state_map, _, approver_map = _load_lookup_maps(
            db,
            state_ids=state_ids,
            org_ids=org_ids,
            org_type_ids=set(),
        )
    return [
        PlayerProfileResponse(
            id=p.id,
            user_id=p.user_id,
            full_name=p.full_name,
            date_of_birth=p.date_of_birth,
            gender=p.gender,
            phone=p.phone,
            height_cm=p.height_cm,
            weight_kg=p.weight_kg,
            dominant_side=p.dominant_side,
            playing_positions=list(p.playing_positions),
            primary_position=p.primary_position,
            jersey_number=p.jersey_number,
            bio=p.bio,
            is_minor=p.is_minor,
            guardian_name=p.guardian_name,
            guardian_consent=p.guardian_consent,
            state_id=p.state_id,
            state_name=state_map.get(p.state_id, "Unknown"),
            approver_org_id=p.approver_org_id,
            approver_label=_format_approver_label(
                approver_map,
                approver_org_id=p.approver_org_id,
            ),
            verification_status=p.verification_status,  # type: ignore[arg-type]
            rejection_reason=p.rejection_reason,
            reviewed_at=p.reviewed_at,
            created_at=p.created_at,
        )
        for p in players
    ]


def _hydrate_coaches(
    db: Session,
    coaches: Sequence[CoachProfile],
    *,
    state_map: dict[uuid.UUID, str] | None = None,
    approver_map: dict[uuid.UUID, tuple[str, str]] | None = None,
) -> list[CoachProfileResponse]:
    if not coaches:
        return []
    if state_map is None or approver_map is None:
        state_ids = {c.state_id for c in coaches}
        org_ids = {c.approver_org_id for c in coaches if c.approver_org_id is not None}
        state_map, _, approver_map = _load_lookup_maps(
            db,
            state_ids=state_ids,
            org_ids=org_ids,
            org_type_ids=set(),
        )
    return [
        CoachProfileResponse(
            id=c.id,
            user_id=c.user_id,
            full_name=c.full_name,
            date_of_birth=c.date_of_birth,
            phone=c.phone,
            experience_years=c.experience_years,
            certifications=c.certifications,
            specialization=c.specialization,
            bio=c.bio,
            state_id=c.state_id,
            state_name=state_map.get(c.state_id, "Unknown"),
            approver_org_id=c.approver_org_id,
            approver_label=_format_approver_label(
                approver_map,
                approver_org_id=c.approver_org_id,
            ),
            verification_status=c.verification_status,  # type: ignore[arg-type]
            rejection_reason=c.rejection_reason,
            reviewed_at=c.reviewed_at,
            created_at=c.created_at,
        )
        for c in coaches
    ]


def _hydrate_orgs(
    db: Session,
    orgs: Sequence[Organization],
    *,
    state_map: dict[uuid.UUID, str] | None = None,
    org_type_map: dict[uuid.UUID, OrganizationType] | None = None,
    approver_map: dict[uuid.UUID, tuple[str, str]] | None = None,
) -> list[OrganizationSubmissionResponse]:
    if not orgs:
        return []
    if state_map is None or org_type_map is None or approver_map is None:
        state_ids = {o.state_id for o in orgs if o.state_id is not None}
        org_ids = {o.parent_org_id for o in orgs if o.parent_org_id is not None}
        org_type_ids = {o.org_type_id for o in orgs}
        state_map, org_type_map, approver_map = _load_lookup_maps(
            db,
            state_ids=state_ids,
            org_ids=org_ids,
            org_type_ids=org_type_ids,
        )
    results: list[OrganizationSubmissionResponse] = []
    for org in orgs:
        org_type = org_type_map.get(org.org_type_id)
        tier_hint = (
            org_type.approver_type_code.title()
            if org_type and org_type.approver_type_code
            else None
        )
        results.append(
            OrganizationSubmissionResponse(
                id=org.id,
                name=org.name,
                org_type_code=org_type.code if org_type else "club",
                org_type_name=org_type.name if org_type else "Club",
                state_id=org.state_id,
                state_name=state_map.get(org.state_id) if org.state_id else None,
                parent_org_id=org.parent_org_id,
                approver_label=_format_approver_label(
                    approver_map,
                    approver_org_id=org.parent_org_id,
                    expected_tier_hint=tier_hint,
                ),
                registration_number=org.registration_number,
                city=org.city,
                contact_email=org.contact_email,
                contact_phone=org.contact_phone,
                verification_status=org.verification_status,  # type: ignore[arg-type]
                rejection_reason=org.rejection_reason,
                reviewed_at=org.reviewed_at,
                created_at=org.created_at,
            )
        )
    return results


def get_my_profiles(db: Session, *, user: User) -> MyProfilesResponse:
    """Return the authenticated user's Player, Coach, and Association submissions."""
    player = db.scalar(
        select(AthleteProfile).where(
            AthleteProfile.user_id == user.id,
            AthleteProfile.is_deleted.is_(False),
        )
    )
    coach = db.scalar(
        select(CoachProfile).where(
            CoachProfile.user_id == user.id,
            CoachProfile.is_deleted.is_(False),
        )
    )
    orgs = db.scalars(
        select(Organization)
        .where(
            Organization.created_by_user_id == user.id,
            Organization.is_deleted.is_(False),
        )
        .order_by(Organization.created_at.desc())
        .limit(100)
    ).all()

    players = [player] if player else []
    coaches = [coach] if coach else []
    state_ids = (
        {p.state_id for p in players}
        | {c.state_id for c in coaches}
        | {o.state_id for o in orgs if o.state_id is not None}
    )
    org_ids = (
        {p.approver_org_id for p in players if p.approver_org_id is not None}
        | {c.approver_org_id for c in coaches if c.approver_org_id is not None}
        | {o.parent_org_id for o in orgs if o.parent_org_id is not None}
    )
    org_type_ids = {o.org_type_id for o in orgs}
    state_map, org_type_map, approver_map = _load_lookup_maps(
        db,
        state_ids=state_ids,
        org_ids=org_ids,
        org_type_ids=org_type_ids,
    )

    player_list = _hydrate_players(db, players, state_map=state_map, approver_map=approver_map)
    coach_list = _hydrate_coaches(db, coaches, state_map=state_map, approver_map=approver_map)
    org_list = _hydrate_orgs(
        db,
        orgs,
        state_map=state_map,
        org_type_map=org_type_map,
        approver_map=approver_map,
    )
    return MyProfilesResponse(
        player_profile=player_list[0] if player_list else None,
        coach_profile=coach_list[0] if coach_list else None,
        organizations=org_list,
    )


def upsert_player_profile(
    db: Session,
    *,
    user: User,
    payload: PlayerProfileUpsertRequest,
) -> PlayerProfileResponse:
    """Create or update a Player profile and route verification to selected Club/State."""
    sport = get_default_rollball_sport(db)
    state, approver_org = validate_member_approver_org(
        db,
        state_id=payload.state_id,
        approver_org_id=payload.approver_org_id,
    )
    is_minor = compute_age_years(payload.date_of_birth) < 18

    existing = db.scalar(
        select(AthleteProfile).where(
            AthleteProfile.user_id == user.id,
            AthleteProfile.is_deleted.is_(False),
        )
    )
    approver_id = approver_org.id if approver_org else None

    if existing is None:
        profile = AthleteProfile(
            user_id=user.id,
            sport_id=sport.id,
            full_name=payload.full_name,
            date_of_birth=payload.date_of_birth,
            gender=payload.gender,
            phone=payload.phone,
            height_cm=payload.height_cm,
            weight_kg=payload.weight_kg,
            dominant_side=payload.dominant_side,
            playing_positions=list(payload.playing_positions),
            primary_position=payload.primary_position,
            jersey_number=payload.jersey_number,
            bio=payload.bio,
            is_minor=is_minor,
            guardian_name=payload.guardian_name if is_minor else None,
            guardian_consent=payload.guardian_consent if is_minor else False,
            state_id=state.id,
            approver_org_id=approver_id,
            verification_status="pending",
        )
        db.add(profile)
        db.flush()
    else:
        deactivate_user_role(db, user_id=user.id, role_code=ROLE_PLAYER)
        existing.full_name = payload.full_name
        existing.date_of_birth = payload.date_of_birth
        existing.gender = payload.gender
        existing.phone = payload.phone
        existing.height_cm = payload.height_cm
        existing.weight_kg = payload.weight_kg
        existing.dominant_side = payload.dominant_side
        existing.playing_positions = list(payload.playing_positions)
        existing.primary_position = payload.primary_position
        existing.jersey_number = payload.jersey_number
        existing.bio = payload.bio
        existing.is_minor = is_minor
        existing.guardian_name = payload.guardian_name if is_minor else None
        existing.guardian_consent = payload.guardian_consent if is_minor else False
        existing.state_id = state.id
        existing.approver_org_id = approver_id
        existing.verification_status = "pending"
        existing.reviewed_by_user_id = None
        existing.reviewed_at = None
        existing.rejection_reason = None
        profile = existing

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="profile.player_submitted",
        resource_type="athlete_profile",
        resource_id=str(profile.id),
        metadata={"approver_org_id": str(approver_id) if approver_id else "super_admin"},
    )
    db.commit()
    db.refresh(profile)
    return _hydrate_players(db, [profile])[0]


def upsert_coach_profile(
    db: Session,
    *,
    user: User,
    payload: CoachProfileUpsertRequest,
) -> CoachProfileResponse:
    """Create or update a Coach profile and route verification to selected Club/State."""
    sport = get_default_rollball_sport(db)
    state, approver_org = validate_member_approver_org(
        db,
        state_id=payload.state_id,
        approver_org_id=payload.approver_org_id,
    )
    approver_id = approver_org.id if approver_org else None

    existing = db.scalar(
        select(CoachProfile).where(
            CoachProfile.user_id == user.id,
            CoachProfile.is_deleted.is_(False),
        )
    )
    if existing is None:
        profile = CoachProfile(
            user_id=user.id,
            sport_id=sport.id,
            full_name=payload.full_name,
            date_of_birth=payload.date_of_birth,
            phone=payload.phone,
            experience_years=payload.experience_years,
            certifications=payload.certifications,
            specialization=payload.specialization,
            bio=payload.bio,
            state_id=state.id,
            approver_org_id=approver_id,
            verification_status="pending",
        )
        db.add(profile)
        db.flush()
    else:
        deactivate_user_role(db, user_id=user.id, role_code=ROLE_COACH)
        existing.full_name = payload.full_name
        existing.date_of_birth = payload.date_of_birth
        existing.phone = payload.phone
        existing.experience_years = payload.experience_years
        existing.certifications = payload.certifications
        existing.specialization = payload.specialization
        existing.bio = payload.bio
        existing.state_id = state.id
        existing.approver_org_id = approver_id
        existing.verification_status = "pending"
        existing.reviewed_by_user_id = None
        existing.reviewed_at = None
        existing.rejection_reason = None
        profile = existing

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="profile.coach_submitted",
        resource_type="coach_profile",
        resource_id=str(profile.id),
        metadata={"approver_org_id": str(approver_id) if approver_id else "super_admin"},
    )
    db.commit()
    db.refresh(profile)
    return _hydrate_coaches(db, [profile])[0]


def submit_association(
    db: Session,
    *,
    user: User,
    payload: AssociationSubmitRequest,
) -> OrganizationSubmissionResponse:
    """Register a Club/District/State/National/International body routed up the hierarchy."""
    sport = get_default_rollball_sport(db)
    org_type, state, parent_org = validate_org_hierarchy_selection(
        db,
        org_type_code=payload.org_type_code,
        state_id=payload.state_id,
        parent_org_id=payload.parent_org_id,
    )

    org = Organization(
        name=payload.name,
        org_type_id=org_type.id,
        sport_id=sport.id,
        state_id=state.id if state else None,
        parent_org_id=parent_org.id if parent_org else None,
        registration_number=payload.registration_number,
        city=payload.city,
        contact_email=payload.contact_email,
        contact_phone=payload.contact_phone,
        verification_status="pending",
        created_by_user_id=user.id,
    )
    db.add(org)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="organization.submitted",
        resource_type="organization",
        resource_id=str(org.id),
        metadata={
            "org_type": org_type.code,
            "parent_org_id": str(parent_org.id) if parent_org else "super_admin",
        },
    )
    db.commit()
    db.refresh(org)
    return _hydrate_orgs(db, [org])[0]


def resubmit_association(
    db: Session,
    *,
    user: User,
    org_id: uuid.UUID,
    payload: AssociationSubmitRequest,
) -> OrganizationSubmissionResponse:
    """Allow creator to update and resubmit a pending or rejected organization."""
    org = db.scalar(
        select(Organization).where(Organization.id == org_id, Organization.is_deleted.is_(False))
    )
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")
    if org.created_by_user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the creator can update this organization application.",
        )
    if org.verification_status == "verified":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Verified organizations cannot be resubmitted through onboarding.",
        )

    org_type, state, parent_org = validate_org_hierarchy_selection(
        db,
        org_type_code=payload.org_type_code,
        state_id=payload.state_id,
        parent_org_id=payload.parent_org_id,
    )
    if parent_org and parent_org.id == org.id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="An organization cannot be its own parent.",
        )

    org.name = payload.name
    org.org_type_id = org_type.id
    org.state_id = state.id if state else None
    org.parent_org_id = parent_org.id if parent_org else None
    org.registration_number = payload.registration_number
    org.city = payload.city
    org.contact_email = payload.contact_email
    org.contact_phone = payload.contact_phone
    org.verification_status = "pending"
    org.reviewed_by_user_id = None
    org.reviewed_at = None
    org.rejection_reason = None

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="organization.resubmitted",
        resource_type="organization",
        resource_id=str(org.id),
    )
    db.commit()
    db.refresh(org)
    return _hydrate_orgs(db, [org])[0]


def get_approval_queue(
    db: Session,
    *,
    user: User,
    status_filter: Literal["pending", "verified", "rejected"] = "pending",
) -> ApprovalQueueResponse:
    """List organizations and profiles authorized for review by the caller."""
    super_admin = is_super_admin(db, user.id)
    direct_org_ids = get_direct_admin_org_ids(db, user.id)

    if not super_admin and not direct_org_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Verified organization admin or Super Admin role is required "
                "to review approvals."
            ),
        )

    if super_admin:
        orgs = db.scalars(
            select(Organization)
            .where(
                Organization.is_deleted.is_(False),
                Organization.verification_status == status_filter,
                Organization.parent_org_id.is_(None),
            )
            .order_by(Organization.created_at.desc())
            .limit(100)
        ).all()
        players = db.scalars(
            select(AthleteProfile)
            .where(
                AthleteProfile.is_deleted.is_(False),
                AthleteProfile.verification_status == status_filter,
                AthleteProfile.approver_org_id.is_(None),
            )
            .order_by(AthleteProfile.created_at.desc())
            .limit(100)
        ).all()
        coaches = db.scalars(
            select(CoachProfile)
            .where(
                CoachProfile.is_deleted.is_(False),
                CoachProfile.verification_status == status_filter,
                CoachProfile.approver_org_id.is_(None),
            )
            .order_by(CoachProfile.created_at.desc())
            .limit(100)
        ).all()
    else:
        managed_subtree = get_managed_org_subtree(db, user.id)
        orgs = db.scalars(
            select(Organization)
            .where(
                Organization.is_deleted.is_(False),
                Organization.verification_status == status_filter,
                Organization.parent_org_id.in_(managed_subtree),
            )
            .order_by(Organization.created_at.desc())
            .limit(100)
        ).all()
        players = db.scalars(
            select(AthleteProfile)
            .where(
                AthleteProfile.is_deleted.is_(False),
                AthleteProfile.verification_status == status_filter,
                AthleteProfile.approver_org_id.in_(managed_subtree),
            )
            .order_by(AthleteProfile.created_at.desc())
            .limit(100)
        ).all()
        coaches = db.scalars(
            select(CoachProfile)
            .where(
                CoachProfile.is_deleted.is_(False),
                CoachProfile.verification_status == status_filter,
                CoachProfile.approver_org_id.in_(managed_subtree),
            )
            .order_by(CoachProfile.created_at.desc())
            .limit(100)
        ).all()

    state_ids = (
        {o.state_id for o in orgs if o.state_id is not None}
        | {p.state_id for p in players}
        | {c.state_id for c in coaches}
    )
    org_ids = (
        {o.parent_org_id for o in orgs if o.parent_org_id is not None}
        | {p.approver_org_id for p in players if p.approver_org_id is not None}
        | {c.approver_org_id for c in coaches if c.approver_org_id is not None}
    )
    org_type_ids = {o.org_type_id for o in orgs}
    state_map, org_type_map, approver_map = _load_lookup_maps(
        db,
        state_ids=state_ids,
        org_ids=org_ids,
        org_type_ids=org_type_ids,
    )

    return ApprovalQueueResponse(
        organizations=_hydrate_orgs(
            db,
            orgs,
            state_map=state_map,
            org_type_map=org_type_map,
            approver_map=approver_map,
        ),
        players=_hydrate_players(db, players, state_map=state_map, approver_map=approver_map),
        coaches=_hydrate_coaches(db, coaches, state_map=state_map, approver_map=approver_map),
    )


def decide_organization(
    db: Session,
    *,
    user: User,
    org_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
) -> ApprovalDecisionResponse:
    """Approve or reject a subordinate organization per hierarchy & Super Admin authority."""
    org = db.scalar(
        select(Organization).where(Organization.id == org_id, Organization.is_deleted.is_(False))
    )
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")

    authorized, actor_org_id = resolve_reviewer_authority(
        db,
        user_id=user.id,
        approver_org_id=org.parent_org_id,
    )
    if not authorized:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to review this organization.",
        )

    if org.verification_status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Organization is already {org.verification_status}.",
        )

    now = datetime.now(UTC)
    new_status: Literal["verified", "rejected"] = (
        "verified" if payload.decision == "approved" else "rejected"
    )
    org.verification_status = new_status
    org.reviewed_by_user_id = user.id
    org.reviewed_at = now
    org.rejection_reason = payload.reason if payload.reason and new_status == "rejected" else None

    if new_status == "verified":
        org_type = db.scalar(
            select(OrganizationType).where(OrganizationType.id == org.org_type_id)
        )
        admin_role = org_admin_role_for_level(org_type.code if org_type else "club")
        assign_role(
            db,
            user_id=org.created_by_user_id,
            role_code=admin_role,
            organization_id=org.id,
        )

    record_verification_decision(
        db,
        target_type="organization",
        target_id=org.id,
        actor_user_id=user.id,
        actor_org_id=actor_org_id,
        decision=payload.decision,
        reason=org.rejection_reason,
    )
    record_audit_event(
        db,
        actor_user_id=user.id,
        action=f"organization.{payload.decision}",
        resource_type="organization",
        resource_id=str(org.id),
        metadata={"actor_org_id": str(actor_org_id) if actor_org_id else "super_admin"},
    )
    db.commit()

    return ApprovalDecisionResponse(
        target_type="organization",
        target_id=org.id,
        verification_status=new_status,
        reason=org.rejection_reason,
        reviewed_at=now,
    )


def decide_profile(
    db: Session,
    *,
    user: User,
    profile_type: Literal["player", "coach"],
    profile_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
) -> ApprovalDecisionResponse:
    """Approve or reject a Player or Coach profile within the caller's approval hierarchy."""
    if profile_type == "player":
        profile: AthleteProfile | CoachProfile | None = db.scalar(
            select(AthleteProfile).where(
                AthleteProfile.id == profile_id,
                AthleteProfile.is_deleted.is_(False),
            )
        )
        role_to_grant = ROLE_PLAYER
    else:
        profile = db.scalar(
            select(CoachProfile).where(
                CoachProfile.id == profile_id,
                CoachProfile.is_deleted.is_(False),
            )
        )
        role_to_grant = ROLE_COACH

    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")

    authorized, actor_org_id = resolve_reviewer_authority(
        db,
        user_id=user.id,
        approver_org_id=profile.approver_org_id,
    )
    if not authorized:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to review this profile.",
        )

    if profile.verification_status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Profile is already {profile.verification_status}.",
        )

    now = datetime.now(UTC)
    new_status: Literal["verified", "rejected"] = (
        "verified" if payload.decision == "approved" else "rejected"
    )
    profile.verification_status = new_status
    profile.reviewed_by_user_id = user.id
    profile.reviewed_at = now
    profile.rejection_reason = (
        payload.reason if payload.reason and new_status == "rejected" else None
    )

    if new_status == "verified":
        assign_role(
            db,
            user_id=profile.user_id,
            role_code=role_to_grant,
            organization_id=profile.approver_org_id,
        )

    record_verification_decision(
        db,
        target_type=profile_type,
        target_id=profile.id,
        actor_user_id=user.id,
        actor_org_id=actor_org_id,
        decision=payload.decision,
        reason=profile.rejection_reason,
    )
    record_audit_event(
        db,
        actor_user_id=user.id,
        action=f"profile.{profile_type}_{payload.decision}",
        resource_type=f"{profile_type}_profile",
        resource_id=str(profile.id),
        metadata={"actor_org_id": str(actor_org_id) if actor_org_id else "super_admin"},
    )
    db.commit()

    return ApprovalDecisionResponse(
        target_type=profile_type,
        target_id=profile.id,
        verification_status=new_status,
        reason=profile.rejection_reason,
        reviewed_at=now,
    )
