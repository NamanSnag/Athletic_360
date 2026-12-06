"""Shared strict Pydantic v2 base schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class StrictBaseSchema(BaseModel):
    """Base request/response schema forbidding unexpected fields."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)


class HealthResponse(StrictBaseSchema):
    """Liveness response."""

    status: Literal["ok"]
    service: str
    version: str
    environment: str


class ReadyResponse(StrictBaseSchema):
    """Readiness response including backing store status."""

    status: Literal["ready", "degraded"]
    database: Literal["ok", "error"]
    redis: Literal["ok", "error"]


class ErrorDetail(StrictBaseSchema):
    """Sanitized API error payload."""

    code: str
    message: str
