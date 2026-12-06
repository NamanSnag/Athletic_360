"""Sports Engine API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.sports_engine.models import Sport
from app.modules.sports_engine.schemas import SportSummary

router = APIRouter(prefix="/sports", tags=["sports"])


@router.get("", response_model=list[SportSummary])
def list_sports(
    db: Annotated[Session, Depends(get_db)],
    active_only: bool = Query(default=True, description="Return only enabled sports"),
) -> list[Sport]:
    """List configured sports (Rollball active by default in Release 1)."""
    stmt = select(Sport).where(Sport.is_deleted.is_(False))
    if active_only:
        stmt = stmt.where(Sport.is_active.is_(True))
    stmt = stmt.order_by(Sport.name.asc())
    return list(db.scalars(stmt).all())
