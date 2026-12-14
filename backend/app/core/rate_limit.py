"""Redis-backed rate limiting for authentication and OTP endpoints."""

import logging
from typing import Protocol

from fastapi import HTTPException, status
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.core.redis import get_redis

logger = logging.getLogger(__name__)


class RateLimiter(Protocol):
    """Protocol for rate limiting checks."""

    def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        """Increment counter and raise HTTP 429 if limit is exceeded."""


class RedisRateLimiter:
    """Fixed-window Redis counter rate limiter."""

    def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        settings = get_settings()
        try:
            client = get_redis()
            pipe = client.pipeline()
            pipe.incr(key)
            pipe.expire(key, window_seconds, nx=True)
            count, _ = pipe.execute()
        except RedisError as exc:
            logger.warning(
                "Rate limiter Redis error",
                extra={"extra_data": {"error_type": type(exc).__name__}},
            )
            if settings.environment in {"staging", "production"}:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Rate limiting service temporarily unavailable.",
                ) from exc
            return

        if int(count) > limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait and try again.",
            )


def get_rate_limiter() -> RateLimiter:
    """FastAPI dependency returning the configured rate limiter."""
    return RedisRateLimiter()
