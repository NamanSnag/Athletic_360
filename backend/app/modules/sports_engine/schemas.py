"""Pydantic v2 schemas for Sports Engine."""

import uuid

from app.core.schemas import StrictBaseSchema


class SportSummary(StrictBaseSchema):
    """Public/authenticated summary of a configured sport."""

    id: uuid.UUID
    code: str
    name: str
    is_active: bool
    rule_version: str
