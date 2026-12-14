"""Application configuration and production safety guardrails."""

from functools import lru_cache
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_DEFAULTS = {
    "dev-only-change-me-32-chars-minimum-secret",
    "dev-only-change-me-hmac-audit-key",
    "changeme",
    "secret",
}


class Settings(BaseSettings):
    """Typed environment settings loaded from environment / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["development", "test", "staging", "production"] = "development"
    app_name: str = "Athletic_360 API"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"

    database_url: str = (
        "postgresql+psycopg://athletic360:athletic360_dev_password@localhost:5432/athletic_360"
    )
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret_key: str = "dev-only-change-me-32-chars-minimum-secret"
    hmac_audit_key: str = "dev-only-change-me-hmac-audit-key"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 30
    otp_ttl_seconds: int = 120
    otp_resend_cooldown_seconds: int = 30
    otp_max_attempts: int = 5
    cookie_secure: bool = True

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_from_name: str = "Athletic_360"
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False
    smtp_timeout_seconds: float = 10.0

    seed_super_admin_email: str = ""
    seed_super_admin_password: str = ""
    seed_super_admin_name: str = "Platform Super Admin"

    cors_origins: list[str] = [
        "http://localhost:8081",
        "http://localhost:19006",
        "http://127.0.0.1:8081",
    ]

    @field_validator("otp_ttl_seconds")
    @classmethod
    def _validate_otp_ttl(cls, value: int) -> int:
        if not 60 <= value <= 120:
            raise ValueError("OTP_TTL_SECONDS must be between 60 and 120 seconds.")
        return value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def _validate_production_secrets(self) -> "Settings":
        if self.environment in {"staging", "production"}:
            if (
                self.jwt_secret_key in _INSECURE_DEFAULTS
                or len(self.jwt_secret_key) < 32
            ):
                raise ValueError(
                    "JWT_SECRET_KEY must be a unique >= 32-char secret in staging/production."
                )
            if (
                self.hmac_audit_key in _INSECURE_DEFAULTS
                or len(self.hmac_audit_key) < 32
            ):
                raise ValueError(
                    "HMAC_AUDIT_KEY must be a unique >= 32-char secret in staging/production."
                )
            if "*" in self.cors_origins:
                raise ValueError("Wildcard CORS origins are disallowed in staging/production.")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in staging/production.")
            if not self.smtp_host or not self.smtp_from_email:
                raise ValueError(
                    "SMTP_HOST and SMTP_FROM_EMAIL must be configured in staging/production."
                )
            if self.seed_super_admin_password and (
                self.seed_super_admin_password in _INSECURE_DEFAULTS
                or len(self.seed_super_admin_password) < 12
            ):
                raise ValueError(
                    "SEED_SUPER_ADMIN_PASSWORD must be >= 12 chars and non-default."
                )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
