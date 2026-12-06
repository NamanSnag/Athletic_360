"""Sport registry model (FR-0001 Rollball-first multi-sport foundation)."""

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import BaseModel


class Sport(BaseModel):
    """Configurable registry of supported sports."""

    __tablename__ = "sports"

    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rule_version: Mapped[str] = mapped_column(String(50), nullable=False, default="pending-signoff")
