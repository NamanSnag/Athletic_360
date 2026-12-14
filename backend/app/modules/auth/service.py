"""Authentication business logic: Argon2id signup, 2-min email OTP, session rotation."""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.core.config import get_settings
from app.core.email import EmailDeliveryError, EmailSender
from app.core.rate_limit import RateLimiter
from app.core.security import (
    constant_time_equals,
    create_access_token,
    ensure_utc,
    generate_opaque_token,
    generate_otp_code,
    hash_password,
    hmac_sha256_hex,
    verify_dummy_password,
    verify_password,
)
from app.modules.audit.service import record_audit_event
from app.modules.auth.models import AccountCredential, Session, User, VerificationToken
from app.modules.auth.schemas import (
    AuthSessionResponse,
    LoginRequest,
    MeResponse,
    OtpChallengeResponse,
    ResendOtpRequest,
    RoleAssignmentSummary,
    SignupRequest,
    SwitchContextRequest,
    TokenRefreshResponse,
    UserSummary,
    VerifyOtpRequest,
)
from app.modules.authz.service import get_user_roles, is_super_admin

REFRESH_COOKIE_NAME = "athletic360_refresh_token"
ProfileType = Literal["player", "coach", "association", "super_admin"]
ProfileStateResolver = Callable[[DbSession, uuid.UUID], tuple[bool, ProfileType | None]]


def mask_email(email: str) -> str:
    """Return a masked email string safe for UI display."""
    local, _, domain = email.partition("@")
    if len(local) <= 1:
        masked_local = "*"
    elif len(local) == 2:
        masked_local = f"{local[0]}*"
    else:
        masked_local = f"{local[0]}***{local[-1]}"
    return f"{masked_local}@{domain}"


def _role_infos_to_summaries(db: DbSession, user_id: uuid.UUID) -> list[RoleAssignmentSummary]:
    return [
        RoleAssignmentSummary(
            role_code=info.role_code,
            role_name=info.role_name,
            organization_id=info.organization_id,
            organization_name=info.organization_name,
            organization_level=info.organization_level,
        )
        for info in get_user_roles(db, user_id)
    ]


def _default_profile_state(db: DbSession, user_id: uuid.UUID) -> tuple[bool, ProfileType | None]:
    if is_super_admin(db, user_id):
        return False, "super_admin"
    return True, None


def _bound_otp_digest(*, challenge_token: str, purpose: str, otp_code: str) -> str:
    return hmac_sha256_hex(f"{challenge_token}:{purpose}:{otp_code}")


def _issue_otp_challenge(
    db: DbSession,
    email_sender: EmailSender,
    *,
    user: User,
    purpose: Literal["signup_email_otp"] = "signup_email_otp",
) -> OtpChallengeResponse:
    settings = get_settings()
    now = datetime.now(UTC)

    # Invalidate prior unconsumed tokens for the same user & purpose.
    prior_tokens = db.scalars(
        select(VerificationToken).where(
            VerificationToken.user_id == user.id,
            VerificationToken.purpose == purpose,
            VerificationToken.consumed_at.is_(None),
            VerificationToken.is_deleted.is_(False),
        )
    ).all()
    for prior in prior_tokens:
        prior.consumed_at = now

    otp_code = generate_otp_code()
    challenge_token = generate_opaque_token(32)
    expires_at = now + timedelta(seconds=settings.otp_ttl_seconds)

    token_row = VerificationToken(
        user_id=user.id,
        purpose=purpose,
        challenge_token_hash=hmac_sha256_hex(challenge_token),
        otp_hash=_bound_otp_digest(
            challenge_token=challenge_token,
            purpose=purpose,
            otp_code=otp_code,
        ),
        expires_at=expires_at,
        attempts=0,
        max_attempts=settings.otp_max_attempts,
    )
    db.add(token_row)
    db.flush()

    try:
        email_sender.send_otp_email(
            to_email=user.email,
            otp_code=otp_code,
            purpose=purpose,
            expires_in_seconds=settings.otp_ttl_seconds,
        )
    except EmailDeliveryError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to send verification OTP email right now. Please try again shortly.",
        ) from exc

    return OtpChallengeResponse(
        challenge_token=challenge_token,
        purpose=purpose,
        expires_in_seconds=settings.otp_ttl_seconds,
        masked_email=mask_email(user.email),
        message=(
            f"A 6-digit verification code has been sent to {mask_email(user.email)}. "
            f"Verify within {settings.otp_ttl_seconds} seconds."
        ),
    )


def _create_authenticated_session(
    db: DbSession,
    *,
    user: User,
    client_type: Literal["web", "mobile"],
    audit_action: str,
    audit_metadata: dict[str, str],
    profile_state_resolver: ProfileStateResolver | None = None,
) -> tuple[AuthSessionResponse, str]:
    settings = get_settings()
    now = datetime.now(UTC)
    user.last_login_at = now

    raw_refresh_token = generate_opaque_token(48)
    session_row = Session(
        user_id=user.id,
        family_id=uuid.uuid4(),
        refresh_token_hash=hmac_sha256_hex(raw_refresh_token),
        client_type=client_type,
        expires_at=now + timedelta(days=settings.refresh_token_ttl_days),
    )
    db.add(session_row)

    roles = _role_infos_to_summaries(db, user.id)
    active_context = roles[0] if roles else None
    resolver = profile_state_resolver or _default_profile_state
    requires_profile_setup, profile_type = resolver(db, user.id)
    access_token = create_access_token(
        str(user.id),
        {"token_type": "access", "session_family": str(session_row.family_id)},
    )

    record_audit_event(
        db,
        actor_user_id=user.id,
        action=audit_action,
        resource_type="session",
        resource_id=str(session_row.family_id),
        metadata=audit_metadata,
    )
    db.commit()

    response = AuthSessionResponse(
        access_token=access_token,
        expires_in=settings.access_token_ttl_minutes * 60,
        user=UserSummary.model_validate(user),
        roles=roles,
        active_context=active_context,
        requires_profile_setup=requires_profile_setup,
        profile_type=profile_type,
        refresh_token=raw_refresh_token if client_type == "mobile" else None,
    )
    return response, raw_refresh_token


def signup_user(
    db: DbSession,
    email_sender: EmailSender,
    rate_limiter: RateLimiter,
    *,
    payload: SignupRequest,
    client_ip: str,
) -> OtpChallengeResponse:
    """Register a user with Argon2id password hash and dispatch a 2-minute email OTP."""
    rate_limiter.check(f"rl:signup:ip:{client_ip}", limit=10, window_seconds=300)
    rate_limiter.check(
        f"rl:signup:email:{hmac_sha256_hex(payload.email)}",
        limit=5,
        window_seconds=300,
    )

    existing = db.scalar(
        select(User).where(User.email == payload.email, User.is_deleted.is_(False))
    )
    if existing is not None:
        if existing.status != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is suspended. Contact platform support.",
            )
        if existing.is_email_verified:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Please sign in.",
            )
        # Allow completing an unverified signup with fresh hashed password & OTP.
        existing.display_name = payload.display_name.strip()
        credential = db.scalar(
            select(AccountCredential).where(AccountCredential.user_id == existing.id)
        )
        new_hash = hash_password(payload.password)
        if credential is None:
            db.add(AccountCredential(user_id=existing.id, password_hash=new_hash))
        else:
            credential.password_hash = new_hash
            credential.password_updated_at = datetime.now(UTC)
        user = existing
    else:
        user = User(
            email=payload.email,
            display_name=payload.display_name.strip(),
            is_email_verified=False,
            status="active",
        )
        db.add(user)
        db.flush()
        db.add(
            AccountCredential(
                user_id=user.id,
                password_hash=hash_password(payload.password),
            )
        )

    challenge = _issue_otp_challenge(
        db,
        email_sender,
        user=user,
        purpose="signup_email_otp",
    )
    record_audit_event(
        db,
        actor_user_id=user.id,
        action="auth.signup_otp_sent",
        resource_type="user",
        resource_id=str(user.id),
    )
    db.commit()
    return challenge


def login_user(
    db: DbSession,
    rate_limiter: RateLimiter,
    *,
    payload: LoginRequest,
    client_ip: str,
    profile_state_resolver: ProfileStateResolver | None = None,
) -> tuple[AuthSessionResponse, str]:
    """Verify email + Argon2id password directly against DB and issue JWT session."""
    rate_limiter.check(f"rl:login:ip:{client_ip}", limit=15, window_seconds=300)
    rate_limiter.check(
        f"rl:login:email:{hmac_sha256_hex(payload.email)}",
        limit=8,
        window_seconds=300,
    )

    user = db.scalar(
        select(User).where(User.email == payload.email, User.is_deleted.is_(False))
    )
    credential = (
        db.scalar(select(AccountCredential).where(AccountCredential.user_id == user.id))
        if user is not None
        else None
    )

    if user is None or credential is None:
        verify_dummy_password()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not verify_password(payload.password, credential.password_hash):
        record_audit_event(
            db,
            actor_user_id=user.id,
            action="auth.login_failed",
            resource_type="user",
            resource_id=str(user.id),
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is suspended. Contact platform support.",
        )

    if not user.is_email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified yet. Please complete signup OTP verification.",
        )

    return _create_authenticated_session(
        db,
        user=user,
        client_type=payload.client_type,
        audit_action="auth.password_login",
        audit_metadata={"client_type": payload.client_type},
        profile_state_resolver=profile_state_resolver,
    )


def resend_otp_challenge(
    db: DbSession,
    email_sender: EmailSender,
    rate_limiter: RateLimiter,
    *,
    payload: ResendOtpRequest,
    client_ip: str,
) -> OtpChallengeResponse:
    """Issue a fresh 2-minute signup OTP for an active challenge after cooldown."""
    settings = get_settings()
    rate_limiter.check(f"rl:resend:ip:{client_ip}", limit=10, window_seconds=300)

    token_row = db.scalar(
        select(VerificationToken).where(
            VerificationToken.challenge_token_hash == hmac_sha256_hex(payload.challenge_token),
            VerificationToken.is_deleted.is_(False),
        )
    )
    if token_row is None or token_row.consumed_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification session is no longer active. Please sign up again.",
        )

    now = datetime.now(UTC)
    cooldown_until = ensure_utc(token_row.created_at) + timedelta(
        seconds=settings.otp_resend_cooldown_seconds
    )
    if cooldown_until > now:
        remaining = max(1, int((cooldown_until - now).total_seconds()))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Please wait {remaining} seconds before requesting another OTP.",
        )

    user = db.scalar(
        select(User).where(User.id == token_row.user_id, User.is_deleted.is_(False))
    )
    if user is None or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is not eligible for verification.",
        )

    challenge = _issue_otp_challenge(
        db,
        email_sender,
        user=user,
        purpose="signup_email_otp",
    )
    record_audit_event(
        db,
        actor_user_id=user.id,
        action="auth.otp_resent",
        resource_type="user",
        resource_id=str(user.id),
    )
    db.commit()
    return challenge


def verify_otp_and_create_session(
    db: DbSession,
    rate_limiter: RateLimiter,
    *,
    payload: VerifyOtpRequest,
    client_ip: str,
    profile_state_resolver: ProfileStateResolver | None = None,
) -> tuple[AuthSessionResponse, str]:
    """Verify the 6-digit signup OTP within the 1-2 min window and issue JWT session."""
    challenge_hash = hmac_sha256_hex(payload.challenge_token)
    rate_limiter.check(f"rl:verify:ip:{client_ip}", limit=20, window_seconds=300)
    rate_limiter.check(f"rl:verify:challenge:{challenge_hash}", limit=8, window_seconds=300)

    token_row = db.scalar(
        select(VerificationToken)
        .where(
            VerificationToken.challenge_token_hash == challenge_hash,
            VerificationToken.is_deleted.is_(False),
        )
        .with_for_update()
    )
    if token_row is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used verification challenge.",
        )

    if token_row.attempts >= token_row.max_attempts:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Maximum OTP attempts reached. Please sign up again.",
        )

    if token_row.consumed_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used verification challenge.",
        )

    now = datetime.now(UTC)
    if ensure_utc(token_row.expires_at) <= now:
        token_row.consumed_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification code has expired. Please request a new OTP.",
        )

    submitted_otp_hash = _bound_otp_digest(
        challenge_token=payload.challenge_token,
        purpose=token_row.purpose,
        otp_code=payload.otp_code,
    )
    if not constant_time_equals(submitted_otp_hash, token_row.otp_hash):
        token_row.attempts += 1
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect verification code.",
        )

    user = db.scalar(
        select(User).where(User.id == token_row.user_id, User.is_deleted.is_(False))
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account not found.")
    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is suspended. Contact platform support.",
        )

    token_row.consumed_at = now
    user.is_email_verified = True

    return _create_authenticated_session(
        db,
        user=user,
        client_type=payload.client_type,
        audit_action="auth.signup_otp_verified",
        audit_metadata={"purpose": token_row.purpose, "client_type": payload.client_type},
        profile_state_resolver=profile_state_resolver,
    )


def refresh_access_session(
    db: DbSession,
    *,
    raw_refresh_token: str | None,
    client_type: Literal["web", "mobile"],
) -> tuple[TokenRefreshResponse, str]:
    """Rotate refresh token and revoke entire session family on token reuse."""
    settings = get_settings()
    if not raw_refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token.",
        )

    token_hash = hmac_sha256_hex(raw_refresh_token)
    session_row = db.scalar(
        select(Session)
        .where(
            Session.refresh_token_hash == token_hash,
            Session.is_deleted.is_(False),
        )
        .with_for_update()
    )
    if session_row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    if session_row.client_type != client_type:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token channel mismatch.",
        )

    now = datetime.now(UTC)
    if session_row.revoked_at is not None or session_row.replaced_by_session_id is not None:
        family_sessions = db.scalars(
            select(Session).where(
                Session.family_id == session_row.family_id,
                Session.revoked_at.is_(None),
            )
        ).all()
        for fam_sess in family_sessions:
            fam_sess.revoked_at = now
        record_audit_event(
            db,
            actor_user_id=session_row.user_id,
            action="auth.refresh_reuse_revoked",
            resource_type="session_family",
            resource_id=str(session_row.family_id),
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session revoked due to refresh token reuse.",
        )

    if ensure_utc(session_row.expires_at) <= now:
        session_row.revoked_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired.",
        )

    user = db.scalar(
        select(User).where(User.id == session_row.user_id, User.is_deleted.is_(False))
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account not found.")
    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is suspended. Contact platform support.",
        )

    next_raw_refresh = generate_opaque_token(48)
    next_session = Session(
        user_id=user.id,
        family_id=session_row.family_id,
        refresh_token_hash=hmac_sha256_hex(next_raw_refresh),
        client_type=client_type,
        expires_at=now + timedelta(days=settings.refresh_token_ttl_days),
    )
    db.add(next_session)
    db.flush()

    session_row.revoked_at = now
    session_row.replaced_by_session_id = next_session.id
    db.commit()

    access_token = create_access_token(
        str(user.id),
        {"token_type": "access", "session_family": str(session_row.family_id)},
    )
    payload = TokenRefreshResponse(
        access_token=access_token,
        expires_in=settings.access_token_ttl_minutes * 60,
        refresh_token=next_raw_refresh if client_type == "mobile" else None,
    )
    return payload, next_raw_refresh


def logout_session(db: DbSession, *, raw_refresh_token: str | None) -> None:
    """Revoke the session family associated with the supplied refresh token."""
    if not raw_refresh_token:
        return
    token_hash = hmac_sha256_hex(raw_refresh_token)
    session_row = db.scalar(select(Session).where(Session.refresh_token_hash == token_hash))
    if session_row is None:
        return
    now = datetime.now(UTC)
    family_sessions = db.scalars(
        select(Session).where(
            Session.family_id == session_row.family_id,
            Session.revoked_at.is_(None),
        )
    ).all()
    for fam_sess in family_sessions:
        fam_sess.revoked_at = now
    record_audit_event(
        db,
        actor_user_id=session_row.user_id,
        action="auth.logout",
        resource_type="session_family",
        resource_id=str(session_row.family_id),
    )
    db.commit()


def build_me_response(
    db: DbSession,
    user: User,
    *,
    profile_state_resolver: ProfileStateResolver | None = None,
) -> MeResponse:
    """Build current user profile & role assignment state."""
    roles = _role_infos_to_summaries(db, user.id)
    resolver = profile_state_resolver or _default_profile_state
    requires_setup, profile_type = resolver(db, user.id)
    return MeResponse(
        user=UserSummary.model_validate(user),
        roles=roles,
        active_context=roles[0] if roles else None,
        requires_profile_setup=requires_setup,
        profile_type=profile_type,
    )


def switch_active_context(
    db: DbSession,
    *,
    user: User,
    payload: SwitchContextRequest,
) -> RoleAssignmentSummary:
    """Validate that user holds the requested role + organization assignment."""
    roles = _role_infos_to_summaries(db, user.id)
    for role in roles:
        if role.role_code == payload.role_code and role.organization_id == payload.organization_id:
            return role
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not hold the requested role or organization scope.",
    )
