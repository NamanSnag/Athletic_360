"""Redacting structured JSON logging."""

import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

SENSITIVE_KEYS = frozenset(
    {
        "password",
        "password_hash",
        "token",
        "access_token",
        "refresh_token",
        "secret",
        "authorization",
        "cookie",
        "set-cookie",
        "otp",
        "otp_code",
        "challenge_token",
        "smtp_password",
        "email",
        "phone",
        "contact_phone",
        "contact_email",
        "guardian_name",
        "date_of_birth",
    }
)

_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def redact_value(key: str | None, value: Any) -> Any:
    """Redact sensitive dictionary keys, bearer tokens, and email patterns."""
    if key and key.lower() in SENSITIVE_KEYS:
        return "[REDACTED]"
    if isinstance(value, dict):
        return {k: redact_value(k, v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_value(None, item) for item in value]
    if isinstance(value, str):
        sanitized = _BEARER_RE.sub(r"\1[REDACTED]", value)
        sanitized = _EMAIL_RE.sub("[REDACTED_EMAIL]", sanitized)
        return sanitized
    return value


class RedactingJsonFormatter(logging.Formatter):
    """Structured JSON log formatter that redacts PII and secrets."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_value(None, record.getMessage()),
        }
        extra = getattr(record, "extra_data", None)
        if isinstance(extra, dict):
            payload["data"] = redact_value(None, extra)
        if record.exc_info:
            payload["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else None
        return json.dumps(payload, default=str)


def configure_logging(level: int = logging.INFO) -> None:
    """Configure root logger with redacting JSON output."""
    handler = logging.StreamHandler()
    handler.setFormatter(RedactingJsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)
