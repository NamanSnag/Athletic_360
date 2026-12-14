"""International tournament API routes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.models import User
from app.modules.authz.dependencies import get_current_user
from app.modules.tournaments.schemas import (
    CreateTournamentRequest,
    TournamentStatus,
    TournamentSummary,
    UpdateTournamentStatusRequest,
)
from app.modules.tournaments.service import (
    create_international_tournament,
    list_tournaments,
    update_tournament_status,
)

router = APIRouter(prefix="/tournaments", tags=["tournaments"])


@router.get("", response_model=list[TournamentSummary])
def get_tournaments(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    status_filter: Annotated[TournamentStatus | None, Query(alias="status")] = None,
) -> list[TournamentSummary]:
    """List International tournaments."""
    return list_tournaments(db, user=current_user, status_filter=status_filter)


@router.post("", response_model=TournamentSummary, status_code=status.HTTP_201_CREATED)
def post_tournament(
    payload: CreateTournamentRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TournamentSummary:
    """Create an International-level tournament (Super Admin only)."""
    return create_international_tournament(db, user=current_user, payload=payload)


@router.patch("/{tournament_id}/status", response_model=TournamentSummary)
def patch_tournament_status(
    tournament_id: uuid.UUID,
    payload: UpdateTournamentStatusRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> TournamentSummary:
    """Update tournament status (`draft` / `published` / `closed`)."""
    return update_tournament_status(
        db,
        user=current_user,
        tournament_id=tournament_id,
        payload=payload,
    )
