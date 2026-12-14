"""Auth API routes: signup, generic login + 2-minute OTP, verify, refresh, logout, /me."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.email import EmailSender, get_email_sender
from app.core.rate_limit import RateLimiter, get_rate_limiter
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    AuthSessionResponse,
    LoginRequest,
    LogoutRequest,
    MeResponse,
    OtpChallengeResponse,
    RefreshRequest,
    ResendOtpRequest,
    RoleAssignmentSummary,
    SignupRequest,
    SwitchContextRequest,
    TokenRefreshResponse,
    VerifyOtpRequest,
)
from app.modules.auth.service import (
    REFRESH_COOKIE_NAME,
    build_me_response,
    login_user,
    logout_session,
    refresh_access_session,
    resend_otp_challenge,
    signup_user,
    switch_active_context,
    verify_otp_and_create_session,
)
from app.modules.authz.dependencies import get_current_user
from app.modules.profiles.service import determine_profile_state

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _cookie_secure(request: Request) -> bool:
    settings = get_settings()
    if settings.environment in {"staging", "production"}:
        return True
    return settings.cookie_secure and request.url.scheme == "https"


def _set_refresh_cookie(request: Request, response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=_cookie_secure(request),
        samesite="lax",
        max_age=settings.refresh_token_ttl_days * 86400,
        path="/api/v1/auth",
    )


def _delete_refresh_cookie(request: Request, response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/api/v1/auth",
        httponly=True,
        secure=_cookie_secure(request),
        samesite="lax",
    )


@router.post("/signup", response_model=OtpChallengeResponse, status_code=status.HTTP_201_CREATED)
def signup(
    payload: SignupRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    email_sender: Annotated[EmailSender, Depends(get_email_sender)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> OtpChallengeResponse:
    """Create account with Argon2id hashed password and send a 2-minute email OTP."""
    return signup_user(
        db,
        email_sender,
        rate_limiter,
        payload=payload,
        client_ip=_client_ip(request),
    )


@router.post("/login", response_model=AuthSessionResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> AuthSessionResponse:
    """Verify email + password against PostgreSQL and issue persistent JWT session."""
    session_payload, raw_refresh = login_user(
        db,
        rate_limiter,
        payload=payload,
        client_ip=_client_ip(request),
        profile_state_resolver=determine_profile_state,
    )
    if payload.client_type == "web":
        _set_refresh_cookie(request, response, raw_refresh)
    return session_payload


@router.post("/resend-otp", response_model=OtpChallengeResponse)
def resend_otp(
    payload: ResendOtpRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    email_sender: Annotated[EmailSender, Depends(get_email_sender)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> OtpChallengeResponse:
    """Resend a fresh 2-minute OTP for an active verification challenge."""
    return resend_otp_challenge(
        db,
        email_sender,
        rate_limiter,
        payload=payload,
        client_ip=_client_ip(request),
    )


@router.post("/verify-otp", response_model=AuthSessionResponse)
def verify_otp(
    payload: VerifyOtpRequest,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> AuthSessionResponse:
    """Verify the 6-digit OTP within the 1-2 minute window and issue session tokens."""
    session_payload, raw_refresh = verify_otp_and_create_session(
        db,
        rate_limiter,
        payload=payload,
        client_ip=_client_ip(request),
        profile_state_resolver=determine_profile_state,
    )
    if payload.client_type == "web":
        _set_refresh_cookie(request, response, raw_refresh)
    return session_payload


@router.post("/refresh", response_model=TokenRefreshResponse)
def refresh(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    payload: RefreshRequest | None = None,
) -> TokenRefreshResponse:
    """Rotate refresh token (Web HttpOnly cookie or Mobile SecureStore body)."""
    rate_limiter.check(f"rl:refresh:ip:{_client_ip(request)}", limit=60, window_seconds=60)
    client_type = payload.client_type if payload else "web"
    raw_token = (
        payload.refresh_token
        if client_type == "mobile" and payload
        else (request.cookies.get(REFRESH_COOKIE_NAME) if client_type == "web" else None)
    )
    refreshed, next_raw = refresh_access_session(
        db,
        raw_refresh_token=raw_token,
        client_type=client_type,
    )
    if client_type == "web":
        _set_refresh_cookie(request, response, next_raw)
    return refreshed


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    payload: LogoutRequest | None = None,
) -> None:
    """Revoke refresh token family and clear Web refresh cookie."""
    rate_limiter.check(f"rl:logout:ip:{_client_ip(request)}", limit=60, window_seconds=60)
    raw_token = (
        payload.refresh_token
        if payload and payload.refresh_token
        else request.cookies.get(REFRESH_COOKIE_NAME)
    )
    logout_session(db, raw_refresh_token=raw_token)
    _delete_refresh_cookie(request, response)


@router.get("/me", response_model=MeResponse)
def me(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> MeResponse:
    """Return current authenticated user, active roles, and profile setup requirement."""
    return build_me_response(
        db,
        current_user,
        profile_state_resolver=determine_profile_state,
    )


@router.post("/context", response_model=RoleAssignmentSummary)
def switch_context(
    payload: SwitchContextRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> RoleAssignmentSummary:
    """Switch active role/organization context for the authenticated user."""
    return switch_active_context(db, user=current_user, payload=payload)
