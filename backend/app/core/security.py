"""Cryptographic primitives: Argon2id passwords, JWT access tokens, HMAC-SHA256, OTPs."""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import get_settings

_password_hasher = PasswordHasher()
_DUMMY_ARGON2_HASH = _password_hasher.hash("athletic360-constant-time-dummy-password")


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id digest."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def verify_dummy_password() -> None:
    """Run constant-time Argon2id verification on unknown-account logins."""
    verify_password("non-matching-login-probe", _DUMMY_ARGON2_HASH)


def generate_otp_code() -> str:
    """Generate a cryptographically random 6-digit numeric OTP."""
    return f"{secrets.randbelow(1_000_000):06d}"


def generate_opaque_token(nbytes: int = 32) -> str:
    """Generate a URL-safe cryptographically random opaque token."""
    return secrets.token_urlsafe(nbytes)


def hmac_sha256_hex(value: str, key: str | None = None) -> str:
    """Compute keyed HMAC-SHA256 hex digest for refresh tokens, OTPs, or audit pseudonyms."""
    secret = (key or get_settings().hmac_audit_key).encode("utf-8")
    return hmac.new(secret, value.encode("utf-8"), hashlib.sha256).hexdigest()


def constant_time_equals(left: str, right: str) -> bool:
    """Compare two strings in constant time."""
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def ensure_utc(dt: datetime) -> datetime:
    """Normalize naive SQLite datetimes and aware Postgres datetimes to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def create_access_token(subject: str, extra_claims: dict[str, Any] | None = None) -> str:
    """Issue a short-lived HS256 JWT access token."""
    settings = get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_ttl_minutes)).timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm="HS256")


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate an HS256 JWT access token."""
    settings = get_settings()
    return jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
