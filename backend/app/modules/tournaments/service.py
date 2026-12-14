"""Service layer for International Tournaments managed by Super Admin."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.audit.service import record_audit_event
from app.modules.auth.models import User
from app.modules.authz.service import is_super_admin
from app.modules.organizations.service import get_default_rollball_sport
from app.modules.sports_engine.models import Sport
from app.modules.tournaments.models import Tournament
from app.modules.tournaments.schemas import (
    CreateTournamentRequest,
    TournamentStatus,
    TournamentSummary,
    UpdateTournamentStatusRequest,
)


def _require_super_admin(db: Session, user: User) -> None:
    if not is_super_admin(db, user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Only Super Admin (International Federation) can manage "
                "international tournaments."
            ),
        )


def _to_summary(tournament: Tournament, sport: Sport) -> TournamentSummary:
    return TournamentSummary(
        id=tournament.id,
        sport_id=sport.id,
        sport_code=sport.code,
        sport_name=sport.name,
        title=tournament.title,
        level=tournament.level,
        host_location=tournament.host_location,
        start_date=tournament.start_date,
        end_date=tournament.end_date,
        registration_deadline=tournament.registration_deadline,
        description=tournament.description,
        status=tournament.status,  # type: ignore[arg-type]
        created_at=tournament.created_at,
    )


def create_international_tournament(
    db: Session,
    *,
    user: User,
    payload: CreateTournamentRequest,
) -> TournamentSummary:
    """Create a new International-level Rollball tournament (Super Admin only)."""
    _require_super_admin(db, user)
    sport = get_default_rollball_sport(db)

    tournament = Tournament(
        sport_id=sport.id,
        created_by_user_id=user.id,
        title=payload.title,
        level="international",
        host_location=payload.host_location,
        start_date=payload.start_date,
        end_date=payload.end_date,
        registration_deadline=payload.registration_deadline,
        description=payload.description,
        status=payload.status,
    )
    db.add(tournament)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="tournament.international_created",
        resource_type="tournament",
        resource_id=str(tournament.id),
        metadata={
            "title": tournament.title,
            "level": tournament.level,
            "status": tournament.status,
        },
    )
    db.commit()
    db.refresh(tournament)
    return _to_summary(tournament, sport)


def list_tournaments(
    db: Session,
    *,
    user: User,
    status_filter: TournamentStatus | None = None,
) -> list[TournamentSummary]:
    """List International tournaments (published/closed for users; all for Super Admin)."""
    super_admin = is_super_admin(db, user.id)
    stmt = (
        select(Tournament, Sport)
        .join(Sport, Tournament.sport_id == Sport.id)
        .where(Tournament.is_deleted.is_(False))
        .order_by(Tournament.start_date.asc(), Tournament.created_at.desc())
    )
    if status_filter is not None:
        if not super_admin and status_filter == "draft":
            return []
        stmt = stmt.where(Tournament.status == status_filter)
    elif not super_admin:
        stmt = stmt.where(Tournament.status.in_(("published", "closed")))

    rows = db.execute(stmt.limit(100)).all()
    return [_to_summary(tournament, sport) for tournament, sport in rows]


def update_tournament_status(
    db: Session,
    *,
    user: User,
    tournament_id: uuid.UUID,
    payload: UpdateTournamentStatusRequest,
) -> TournamentSummary:
    """Update International tournament status (Super Admin only)."""
    _require_super_admin(db, user)
    row = db.execute(
        select(Tournament, Sport)
        .join(Sport, Tournament.sport_id == Sport.id)
        .where(Tournament.id == tournament_id, Tournament.is_deleted.is_(False))
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tournament not found.",
        )

    tournament, sport = row
    tournament.status = payload.status
    record_audit_event(
        db,
        actor_user_id=user.id,
        action="tournament.status_updated",
        resource_type="tournament",
        resource_id=str(tournament.id),
        metadata={"status": tournament.status},
    )
    db.commit()
    db.refresh(tournament)
    return _to_summary(tournament, sport)
