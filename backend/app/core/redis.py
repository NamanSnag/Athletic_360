"""Redis client lifecycle and readiness checks."""

from redis import Redis

from app.core.config import get_settings

_redis_client: Redis | None = None


def get_redis() -> Redis:
    """Return a lazily initialized Redis client."""
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        _redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


def close_redis() -> None:
    """Close the shared Redis client on application shutdown."""
    global _redis_client
    if _redis_client is not None:
        _redis_client.close()
        _redis_client = None


def ping_redis(client: Redis | None = None) -> bool:
    """Verify Redis connectivity."""
    redis_client = client or get_redis()
    return bool(redis_client.ping())
