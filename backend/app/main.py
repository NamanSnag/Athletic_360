"""FastAPI application factory, lifecycle, CORS, and health/readiness endpoints."""

import logging
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.database import get_db, ping_database
from app.core.logging import configure_logging
from app.core.redis import close_redis, ping_redis
from app.core.schemas import ErrorDetail, HealthResponse, ReadyResponse

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize logging and release shared connections on shutdown."""
    configure_logging()
    yield
    close_redis()


def create_app() -> FastAPI:
    """Create and configure the Athletic_360 FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )

    dev_origin_regex = (
        r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|"
        r"10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)(:\d+)?$"
        if settings.environment == "development"
        else None
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=dev_origin_regex,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Active-Context",
            "Accept",
            "Cache-Control",
            "Pragma",
            "X-Requested-With",
        ],
    )

    @app.exception_handler(Exception)
    async def _unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "Unhandled server error",
            extra={"extra_data": {"error_type": type(exc).__name__}},
        )
        payload = ErrorDetail(code="internal_error", message="An unexpected error occurred.")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=payload.model_dump(),
        )

    @app.get("/health", response_model=HealthResponse, tags=["system"])
    def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service=settings.app_name,
            version=settings.app_version,
            environment=settings.environment,
        )

    @app.get("/ready", response_model=ReadyResponse, tags=["system"])
    def ready(db: Annotated[Session, Depends(get_db)]) -> JSONResponse:
        db_ok = False
        redis_ok = False
        try:
            db_ok = ping_database(db)
        except Exception:
            logger.warning("Database readiness check failed")
        try:
            redis_ok = ping_redis()
        except Exception:
            logger.warning("Redis readiness check failed")

        all_ok = db_ok and redis_ok
        payload = ReadyResponse(
            status="ready" if all_ok else "degraded",
            database="ok" if db_ok else "error",
            redis="ok" if redis_ok else "error",
        )
        return JSONResponse(
            status_code=status.HTTP_200_OK if all_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(),
        )

    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
