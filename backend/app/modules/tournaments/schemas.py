"""Strict schemas for Super Admin International tournament management."""

import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import model_validator

from app.core.schemas import StrictBaseSchema
from app.modules.auth.schemas import optional_stripped, stripped_min

TournamentStatus = Literal["draft", "published", "closed"]


class CreateTournamentRequest(StrictBaseSchema):
    """Payload for Super Admin creating an International-level tournament."""

    title: Annotated[str, stripped_min(3, 180)]
    host_location: Annotated[str, stripped_min(2, 180)]
    start_date: date
    end_date: date
    registration_deadline: date | None = None
    description: Annotated[str | None, optional_stripped(1, 1000)] = None
    status: Literal["draft", "published"] = "published"

    @model_validator(mode="after")
    def _validate_dates(self) -> "CreateTournamentRequest":
        if self.end_date < self.start_date:
            raise ValueError("End date must be on or after start date.")
        if self.registration_deadline and self.registration_deadline > self.start_date:
            raise ValueError("Registration deadline must be on or before start date.")
        return self


class UpdateTournamentStatusRequest(StrictBaseSchema):
    """Payload for updating a tournament lifecycle status."""

    status: TournamentStatus


class TournamentSummary(StrictBaseSchema):
    """Serialized tournament representation."""

    id: uuid.UUID
    sport_id: uuid.UUID
    sport_code: str
    sport_name: str
    title: str
    level: str
    host_location: str
    start_date: date
    end_date: date
    registration_deadline: date | None
    description: str | None
    status: TournamentStatus
    created_at: datetime
