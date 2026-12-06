"""Foundation tests for health, config guardrails, logging redaction, crypto, and sports."""

import logging

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.core.logging import RedactingJsonFormatter
from app.core.schemas import StrictBaseSchema
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    hmac_sha256_hex,
    verify_password,
)


def test_health_returns_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "Athletic_360 API"


def test_ready_reports_ok_when_db_and_redis_ping(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.main.ping_redis", lambda: True)
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "ok", "redis": "ok"}


def test_ready_returns_503_when_redis_unavailable(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.main.ping_redis", lambda: False)
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "ok", "redis": "error"}


def test_list_sports_defaults_to_active_rollball(client: TestClient) -> None:
    response = client.get("/api/v1/sports")
    assert response.status_code == 200
    sports = response.json()
    assert len(sports) == 1
    assert sports[0]["code"] == "rollball"
    assert sports[0]["is_active"] is True


def test_list_sports_can_include_inactive(client: TestClient) -> None:
    response = client.get("/api/v1/sports?active_only=false")
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()}
    assert codes == {"rollball", "kabaddi"}


def test_strict_schema_forbids_extra_fields() -> None:
    class SampleSchema(StrictBaseSchema):
        name: str

    with pytest.raises(ValidationError):
        SampleSchema(name="Rollball", unexpected="forbidden")


def test_production_settings_reject_insecure_secrets() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="production")


def test_redacting_json_formatter_masks_secrets_and_emails() -> None:
    formatter = RedactingJsonFormatter()
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Auth failed for user@example.com with Bearer abc.def.ghi",
        args=(),
        exc_info=None,
    )
    record.extra_data = {"password": "secret-value", "token": "tok_123", "role": "player"}
    output = formatter.format(record)
    assert "user@example.com" not in output
    assert "abc.def.ghi" not in output
    assert "secret-value" not in output
    assert "tok_123" not in output
    assert "[REDACTED]" in output
    assert "[REDACTED_EMAIL]" in output


def test_security_helpers_roundtrip() -> None:
    digest = hash_password("StrongPass123!")
    assert verify_password("StrongPass123!", digest) is True
    assert verify_password("wrong", digest) is False

    token = create_access_token("user-1", {"role": "player"})
    claims = decode_access_token(token)
    assert claims["sub"] == "user-1"
    assert claims["role"] == "player"

    mac1 = hmac_sha256_hex("refresh-token-value")
    mac2 = hmac_sha256_hex("refresh-token-value")
    assert mac1 == mac2
    assert mac1 != "refresh-token-value"
