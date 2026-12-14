"""Strict Pydantic v2 schemas for auth, 2-minute OTP challenges, and sessions."""

import re
import uuid
from typing import Annotated, Literal

from pydantic import AfterValidator, Field

from app.core.schemas import StrictBaseSchema

_EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_OTP_REGEX = re.compile(r"^\d{6}$")


def normalize_and_validate_email(value: str) -> str:
    """Strip, lowercase, and validate email format without extra dependencies."""
    cleaned = value.strip().lower()
    if len(cleaned) > 255 or not _EMAIL_REGEX.match(cleaned):
        raise ValueError("Enter a valid email address.")
    return cleaned


def validate_password_strength(value: str) -> str:
    """Enforce baseline password length and character variety."""
    if len(value) < 8 or len(value) > 128:
        raise ValueError("Password must be between 8 and 128 characters.")
    has_letter = any(ch.isalpha() for ch in value)
    has_digit = any(ch.isdigit() for ch in value)
    if not (has_letter and has_digit):
        raise ValueError("Password must include at least one letter and one number.")
    return value


def validate_otp_code(value: str) -> str:
    """Ensure OTP is exactly 6 numeric digits."""
    cleaned = value.strip()
    if not _OTP_REGEX.match(cleaned):
        raise ValueError("OTP must be a 6-digit numeric code.")
    return cleaned


def stripped_min(min_len: int, max_len: int):
    """Validate string length after stripping surrounding whitespace."""

    def _validator(value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < min_len or len(cleaned) > max_len:
            raise ValueError(
                f"Value must be between {min_len} and {max_len} non-whitespace characters."
            )
        return cleaned

    return AfterValidator(_validator)


def optional_stripped(min_len: int, max_len: int):
    """Validate optional string after stripping; converts blank strings to None."""

    def _validator(value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) < min_len or len(cleaned) > max_len:
            raise ValueError(
                f"Value must be between {min_len} and {max_len} non-whitespace characters."
            )
        return cleaned

    return AfterValidator(_validator)


ValidEmail = Annotated[str, AfterValidator(normalize_and_validate_email)]
StrongPassword = Annotated[str, AfterValidator(validate_password_strength)]
SixDigitOtp = Annotated[str, AfterValidator(validate_otp_code)]
DisplayNameStr = Annotated[str, stripped_min(2, 120)]


class SignupRequest(StrictBaseSchema):
    """User signup payload with password hashed via Argon2id."""

    email: ValidEmail
    password: StrongPassword
    display_name: DisplayNameStr


class LoginRequest(StrictBaseSchema):
    """Generic credential login payload verifying email and password against PostgreSQL."""

    email: ValidEmail
    password: str = Field(min_length=1, max_length=128)
    client_type: Literal["web", "mobile"] = "web"


class OtpChallengeResponse(StrictBaseSchema):
    """Response returned after issuing a 2-minute signup email OTP challenge."""

    challenge_token: str
    purpose: Literal["signup_email_otp"]
    expires_in_seconds: int
    masked_email: str
    message: str


class VerifyOtpRequest(StrictBaseSchema):
    """Verify a 6-digit OTP within the active 2-minute challenge window."""

    challenge_token: str = Field(min_length=16, max_length=256)
    otp_code: SixDigitOtp
    client_type: Literal["web", "mobile"] = "web"


class ResendOtpRequest(StrictBaseSchema):
    """Request a fresh OTP for an existing unconsumed challenge."""

    challenge_token: str = Field(min_length=16, max_length=256)


class RefreshRequest(StrictBaseSchema):
    """Refresh access token (cookie on Web or body token on Mobile)."""

    refresh_token: str | None = Field(default=None, min_length=16, max_length=512)
    client_type: Literal["web", "mobile"] = "web"


class LogoutRequest(StrictBaseSchema):
    """Revoke current session family."""

    refresh_token: str | None = Field(default=None, min_length=16, max_length=512)


class SwitchContextRequest(StrictBaseSchema):
    """Switch active role/organization scope."""

    role_code: str = Field(min_length=2, max_length=50)
    organization_id: uuid.UUID | None = None


class UserSummary(StrictBaseSchema):
    """Authenticated user identity summary."""

    id: uuid.UUID
    email: str
    display_name: str
    is_email_verified: bool
    status: str


class RoleAssignmentSummary(StrictBaseSchema):
    """Role assignment summary for context switching."""

    role_code: str
    role_name: str
    organization_id: uuid.UUID | None = None
    organization_name: str | None = None
    organization_level: str | None = None


class AuthSessionResponse(StrictBaseSchema):
    """Authenticated session payload returned after OTP verification or /me."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserSummary
    roles: list[RoleAssignmentSummary]
    active_context: RoleAssignmentSummary | None = None
    requires_profile_setup: bool
    profile_type: Literal["player", "coach", "association", "super_admin"] | None = None
    refresh_token: str | None = None


class TokenRefreshResponse(StrictBaseSchema):
    """Response returned on successful refresh token rotation."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    refresh_token: str | None = None


class MeResponse(StrictBaseSchema):
    """Authenticated user profile state and role contexts."""

    user: UserSummary
    roles: list[RoleAssignmentSummary]
    active_context: RoleAssignmentSummary | None = None
    requires_profile_setup: bool
    profile_type: Literal["player", "coach", "association", "super_admin"] | None = None
