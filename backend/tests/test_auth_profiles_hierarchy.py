"""Comprehensive tests for signup, 2-min OTP login, Rollball profiles, and hierarchy."""

import logging
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi import HTTPException, status
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.email import EmailDeliveryError, get_email_sender
from app.core.logging import RedactingJsonFormatter
from app.core.rate_limit import get_rate_limiter
from app.core.security import hmac_sha256_hex
from app.main import app
from app.modules.audit.models import AuditLog, VerificationDecision
from app.modules.auth.models import AccountCredential, User, VerificationToken
from app.modules.auth.models import Session as AuthSession
from app.modules.auth.service import REFRESH_COOKIE_NAME
from app.modules.organizations.models import State
from app.scripts.seed_super_admin import seed_super_admin


class CapturingEmailSender:
    """Deterministic test email sender capturing sent OTPs without network access."""

    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.sent: list[dict[str, object]] = []

    def send_otp_email(
        self,
        *,
        to_email: str,
        otp_code: str,
        purpose: str,
        expires_in_seconds: int,
    ) -> None:
        if self.fail:
            raise EmailDeliveryError("Simulated SMTP failure")
        self.sent.append(
            {
                "to_email": to_email,
                "otp_code": otp_code,
                "purpose": purpose,
                "expires_in_seconds": expires_in_seconds,
            }
        )


class MemoryRateLimiter:
    """In-memory rate limiter for deterministic API tests."""

    def __init__(self) -> None:
        self.counts: dict[str, int] = {}

    def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        del window_seconds
        next_count = self.counts.get(key, 0) + 1
        self.counts[key] = next_count
        if next_count > limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait and try again.",
            )


@pytest.fixture()
def email_capture() -> CapturingEmailSender:
    sender = CapturingEmailSender()
    app.dependency_overrides[get_email_sender] = lambda: sender
    yield sender
    app.dependency_overrides.pop(get_email_sender, None)


@pytest.fixture()
def rate_limiter() -> MemoryRateLimiter:
    limiter = MemoryRateLimiter()
    app.dependency_overrides[get_rate_limiter] = lambda: limiter
    yield limiter
    app.dependency_overrides.pop(get_rate_limiter, None)


def _signup_and_verify(
    client: TestClient,
    email_capture: CapturingEmailSender,
    *,
    email: str,
    password: str = "StrongPass123",
    display_name: str = "Test User",
    client_type: str = "mobile",
) -> dict:
    res = client.post(
        "/api/v1/auth/signup",
        json={"email": email, "password": password, "display_name": display_name},
    )
    assert res.status_code == 201, res.text
    challenge = res.json()
    assert challenge["expires_in_seconds"] == 120
    otp = str(email_capture.sent[-1]["otp_code"])

    verify_res = client.post(
        "/api/v1/auth/verify-otp",
        json={
            "challenge_token": challenge["challenge_token"],
            "otp_code": otp,
            "client_type": client_type,
        },
    )
    assert verify_res.status_code == 200, verify_res.text
    return verify_res.json()


def _login_with_password(
    client: TestClient,
    *,
    email: str,
    password: str,
    client_type: str = "mobile",
) -> dict:
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password, "client_type": client_type},
    )
    assert login_res.status_code == 200, login_res.text
    body = login_res.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    return body


def _auth_header(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def test_signup_hashes_password_argon2id_and_requires_otp(
    client: TestClient,
    db_session: Session,
    email_capture: CapturingEmailSender,
    rate_limiter: MemoryRateLimiter,
) -> None:
    del rate_limiter
    res = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "Riya@Example.com",
            "password": "Password123",
            "display_name": "Riya Patel",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["purpose"] == "signup_email_otp"
    assert body["expires_in_seconds"] == 120
    assert len(email_capture.sent) == 1
    assert email_capture.sent[0]["to_email"] == "riya@example.com"

    user = db_session.scalar(select(User).where(User.email == "riya@example.com"))
    assert user is not None
    assert user.is_email_verified is False
    cred = db_session.scalar(select(AccountCredential).where(AccountCredential.user_id == user.id))
    assert cred is not None
    assert cred.password_hash.startswith("$argon2id$")
    assert "Password123" not in cred.password_hash

    # Reject duplicate verified signup, weak password, and extra unknown field.
    bad_extra = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "extra@example.com",
            "password": "Password123",
            "display_name": "Extra",
            "role": "super_admin",
        },
    )
    assert bad_extra.status_code == 422

    weak = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "weak@example.com",
            "password": "onlyletters",
            "display_name": "Weak",
        },
    )
    assert weak.status_code == 422

    blank_name = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "blank@example.com",
            "password": "Password123",
            "display_name": "   ",
        },
    )
    assert blank_name.status_code == 422

    # Verify first user then assert duplicate verified signup -> 409.
    otp = str(email_capture.sent[0]["otp_code"])
    assert (
        client.post(
            "/api/v1/auth/verify-otp",
            json={"challenge_token": body["challenge_token"], "otp_code": otp},
        ).status_code
        == 200
    )
    dup_verified = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "riya@example.com",
            "password": "Password123",
            "display_name": "Riya Again",
        },
    )
    assert dup_verified.status_code == 409


def test_signup_otp_expiry_attempt_lockout_resend_and_password_login(
    client: TestClient,
    db_session: Session,
    email_capture: CapturingEmailSender,
    rate_limiter: MemoryRateLimiter,
) -> None:
    del rate_limiter
    # 1. Signup issues 2-minute OTP; unverified login is blocked (403).
    signup1 = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "player1@example.com",
            "password": "StrongPass123",
            "display_name": "Player One",
        },
    )
    assert signup1.status_code == 201
    challenge_token = signup1.json()["challenge_token"]
    otp_code = str(email_capture.sent[-1]["otp_code"])

    unverified_login = client.post(
        "/api/v1/auth/login",
        json={"email": "player1@example.com", "password": "StrongPass123"},
    )
    assert unverified_login.status_code == 403

    # Force expiry beyond 2-minute window.
    token_row = db_session.scalar(
        select(VerificationToken).where(
            VerificationToken.challenge_token_hash == hmac_sha256_hex(challenge_token)
        )
    )
    assert token_row is not None
    token_row.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db_session.commit()

    expired_res = client.post(
        "/api/v1/auth/verify-otp",
        json={"challenge_token": challenge_token, "otp_code": otp_code},
    )
    assert expired_res.status_code == 400
    assert "expired" in expired_res.json()["detail"].lower()

    # 2. Re-signup for unverified email -> test 5 wrong OTP attempts lockout -> 429.
    signup2 = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "player1@example.com",
            "password": "StrongPass123",
            "display_name": "Player One",
        },
    )
    assert signup2.status_code == 201
    challenge2 = signup2.json()["challenge_token"]
    good_otp2 = str(email_capture.sent[-1]["otp_code"])
    wrong_otp = "000000" if good_otp2 != "000000" else "999999"

    for _ in range(5):
        bad_try = client.post(
            "/api/v1/auth/verify-otp",
            json={"challenge_token": challenge2, "otp_code": wrong_otp},
        )
        assert bad_try.status_code == 400

    locked_try = client.post(
        "/api/v1/auth/verify-otp",
        json={"challenge_token": challenge2, "otp_code": good_otp2},
    )
    assert locked_try.status_code == 429

    # 3. Test resend cooldown + valid resend after cooldown elapsed -> verifies email.
    signup3 = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "player1@example.com",
            "password": "StrongPass123",
            "display_name": "Player One",
        },
    )
    challenge3 = signup3.json()["challenge_token"]
    too_soon = client.post("/api/v1/auth/resend-otp", json={"challenge_token": challenge3})
    assert too_soon.status_code == 429

    token3 = db_session.scalar(
        select(VerificationToken).where(
            VerificationToken.challenge_token_hash == hmac_sha256_hex(challenge3)
        )
    )
    assert token3 is not None
    token3.created_at = datetime.now(UTC) - timedelta(seconds=35)
    db_session.commit()

    resent = client.post("/api/v1/auth/resend-otp", json={"challenge_token": challenge3})
    assert resent.status_code == 200
    new_challenge = resent.json()["challenge_token"]
    new_otp = str(email_capture.sent[-1]["otp_code"])
    verified = client.post(
        "/api/v1/auth/verify-otp",
        json={"challenge_token": new_challenge, "otp_code": new_otp, "client_type": "mobile"},
    )
    assert verified.status_code == 200
    assert verified.json()["requires_profile_setup"] is True

    # 4. Generic login: non-enumerating 401 on bad credentials, JWT on valid login (no OTP).
    wrong_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "player1@example.com", "password": "WrongPassword1"},
    )
    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword1"},
    )
    assert wrong_pw.status_code == 401
    assert unknown.status_code == 401
    assert wrong_pw.json()["detail"] == unknown.json()["detail"]

    sent_before_login = len(email_capture.sent)
    direct_login = _login_with_password(
        client,
        email="player1@example.com",
        password="StrongPass123",
        client_type="mobile",
    )
    assert len(email_capture.sent) == sent_before_login
    assert direct_login["user"]["email"] == "player1@example.com"
    assert direct_login["refresh_token"] is not None


def test_smtp_failure_returns_503_safely_and_rate_limits_enforced(
    client: TestClient,
    db_session: Session,
    rate_limiter: MemoryRateLimiter,
) -> None:
    del rate_limiter
    failing_sender = CapturingEmailSender(fail=True)
    app.dependency_overrides[get_email_sender] = lambda: failing_sender
    try:
        res = client.post(
            "/api/v1/auth/signup",
            json={
                "email": "smtpfail@example.com",
                "password": "StrongPass123",
                "display_name": "SMTP Fail",
            },
        )
        assert res.status_code == 503
        assert db_session.scalar(select(User).where(User.email == "smtpfail@example.com")) is None
    finally:
        app.dependency_overrides.pop(get_email_sender, None)

    # Verify rate limiter blocks excessive login attempts.
    working_sender = CapturingEmailSender()
    app.dependency_overrides[get_email_sender] = lambda: working_sender
    try:
        for idx in range(8):
            r = client.post(
                "/api/v1/auth/login",
                json={"email": f"user{idx}@example.com", "password": "BadPassword1"},
            )
            assert r.status_code == 401
        for _ in range(7):
            client.post(
                "/api/v1/auth/login",
                json={"email": "burst@example.com", "password": "BadPassword1"},
            )
        blocked = client.post(
            "/api/v1/auth/login",
            json={"email": "burst@example.com", "password": "BadPassword1"},
        )
        assert blocked.status_code == 429
    finally:
        app.dependency_overrides.pop(get_email_sender, None)


def test_web_cookie_and_mobile_refresh_rotation_and_reuse_revocation(
    db_session: Session,
    email_capture: CapturingEmailSender,
    rate_limiter: MemoryRateLimiter,
) -> None:
    from app.core.database import get_db

    del rate_limiter

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app, base_url="https://testserver") as https_client:
            # Web mode over HTTPS: HttpOnly; Secure; SameSite=Lax cookie set, no JSON token.
            web_session = _signup_and_verify(
                https_client,
                email_capture,
                email="webuser@example.com",
                client_type="web",
            )
            assert web_session["refresh_token"] is None
            set_cookie_header = https_client.cookies
            first_cookie = set_cookie_header.get(REFRESH_COOKIE_NAME)
            assert first_cookie is not None

            refreshed = https_client.post("/api/v1/auth/refresh", json={"client_type": "web"})
            assert refreshed.status_code == 200
            assert refreshed.json()["refresh_token"] is None
            assert "Secure" in refreshed.headers.get("set-cookie", "")
            assert "HttpOnly" in refreshed.headers.get("set-cookie", "")
            rotated_cookie = https_client.cookies.get(REFRESH_COOKIE_NAME)
            assert rotated_cookie is not None
            assert rotated_cookie != first_cookie

            # Cross-channel downgrade blocked: web cookie cannot mint JSON mobile refresh token.
            cross_channel = https_client.post(
                "/api/v1/auth/refresh",
                json={"client_type": "mobile"},
            )
            assert cross_channel.status_code == 401

            # Reuse old rotated cookie -> revokes entire family!
            https_client.cookies.set(REFRESH_COOKIE_NAME, first_cookie)
            reused = https_client.post("/api/v1/auth/refresh", json={"client_type": "web"})
            assert reused.status_code == 401

            https_client.cookies.set(REFRESH_COOKIE_NAME, rotated_cookie)
            after_family_revoke = https_client.post(
                "/api/v1/auth/refresh",
                json={"client_type": "web"},
            )
            assert after_family_revoke.status_code == 401

            # Mobile mode: JSON refresh token + logout revocation.
            mobile_session = _signup_and_verify(
                https_client,
                email_capture,
                email="mobuser@example.com",
                client_type="mobile",
            )
            mob_refresh = mobile_session["refresh_token"]
            assert mob_refresh is not None
            logout_res = https_client.post(
                "/api/v1/auth/logout",
                json={"refresh_token": mob_refresh},
            )
            assert logout_res.status_code == 204
            revoked_check = https_client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": mob_refresh, "client_type": "mobile"},
            )
            assert revoked_check.status_code == 401

            # Suspended user blocked on protected endpoints.
            user_row = db_session.scalar(select(User).where(User.email == "mobuser@example.com"))
            assert user_row is not None
            user_row.status = "suspended"
            db_session.commit()
            me_res = https_client.get(
                "/api/v1/auth/me",
                headers=_auth_header(mobile_session["access_token"]),
            )
            assert me_res.status_code == 403
            assert (
                db_session.scalar(select(AuthSession).where(AuthSession.user_id == user_row.id))
                is not None
            )
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_full_hierarchy_club_district_state_national_international_super_admin_and_profiles(
    client: TestClient,
    db_session: Session,
    email_capture: CapturingEmailSender,
    rate_limiter: MemoryRateLimiter,
) -> None:
    del rate_limiter
    # 1. Seeded states & Super Admin.
    states_res = client.get("/api/v1/directory/states")
    assert states_res.status_code == 200
    states = states_res.json()
    assert len(states) == 36
    mh_state = next(s for s in states if s["code"] == "MH")
    ka_state = next(s for s in states if s["code"] == "KA")

    seed_super_admin(
        db_session,
        email="superadmin@athletic360.local",
        password="SuperAdminPass123",
        display_name="Platform Super Admin",
    )
    super_session = _login_with_password(
        client,
        email="superadmin@athletic360.local",
        password="SuperAdminPass123",
    )
    assert super_session["requires_profile_setup"] is False
    assert super_session["profile_type"] == "super_admin"
    super_hdr = _auth_header(super_session["access_token"])

    # 2. Public organization-types excludes 'international' (managed by Super Admin)
    # and rejects direct 'international' registration.
    org_types = client.get("/api/v1/directory/organization-types").json()
    assert [t["code"] for t in org_types] == ["national", "state", "district", "club"]

    nat_user = _signup_and_verify(client, email_capture, email="nat@rollball.in")
    nat_hdr = _auth_header(nat_user["access_token"])
    # Non-admin cannot view approval queue (403).
    assert client.get("/api/v1/approvals/queue", headers=nat_hdr).status_code == 403

    intl_rejected = client.post(
        "/api/v1/profiles/association",
        headers=nat_hdr,
        json={
            "name": "International Rollball Federation",
            "org_type_code": "international",
            "contact_email": "office@irbf.org",
        },
    )
    assert intl_rejected.status_code == 422

    # 3. National Federation created with no parent -> approved directly by Super Admin.
    # National org cannot carry a state_id (422 M-4).
    nat_with_state = client.post(
        "/api/v1/profiles/association",
        headers=nat_hdr,
        json={
            "name": "Invalid State-Scoped National",
            "org_type_code": "national",
            "state_id": mh_state["id"],
            "contact_email": "badnat@rbfi.in",
        },
    )
    assert nat_with_state.status_code == 422

    nat_submit = client.post(
        "/api/v1/profiles/association",
        headers=nat_hdr,
        json={
            "name": "Rollball Federation of India",
            "org_type_code": "national",
            "contact_email": "info@rbfi.in",
        },
    )
    assert nat_submit.status_code == 201, nat_submit.text
    nat_org_id = nat_submit.json()["id"]

    super_queue = client.get("/api/v1/approvals/queue", headers=super_hdr).json()
    assert any(o["id"] == nat_org_id for o in super_queue["organizations"])

    assert (
        client.post(
            f"/api/v1/approvals/organizations/{nat_org_id}/decision",
            headers=super_hdr,
            json={"decision": "approved"},
        ).status_code
        == 200
    )

    # 4. State org (MH) created with parent=National -> approved by National admin.
    mh_user = _signup_and_verify(client, email_capture, email="mh@rollball.in")
    mh_hdr = _auth_header(mh_user["access_token"])
    mh_submit = client.post(
        "/api/v1/profiles/association",
        headers=mh_hdr,
        json={
            "name": "Maharashtra Rollball Association",
            "org_type_code": "state",
            "state_id": mh_state["id"],
            "parent_org_id": nat_org_id,
            "contact_email": "mh@rollball.in",
        },
    )
    assert mh_submit.status_code == 201
    mh_org_id = mh_submit.json()["id"]

    # Wrong tier (e.g. a State org for KA) cannot skip National approval; National approves MH.
    nat_login = _login_with_password(
        client,
        email="nat@rollball.in",
        password="StrongPass123",
    )
    nat_hdr = _auth_header(nat_login["access_token"])
    assert client.post(
        f"/api/v1/approvals/organizations/{mh_org_id}/decision",
        headers=nat_hdr,
        json={"decision": "approved"},
    ).status_code == 200

    # Also create & verify Karnataka State org to verify cross-org 403 isolation.
    ka_user = _signup_and_verify(client, email_capture, email="ka@rollball.in")
    ka_submit = client.post(
        "/api/v1/profiles/association",
        headers=_auth_header(ka_user["access_token"]),
        json={
            "name": "Karnataka Rollball Association",
            "org_type_code": "state",
            "state_id": ka_state["id"],
            "parent_org_id": nat_org_id,
            "contact_email": "ka@rollball.in",
        },
    )
    ka_org_id = ka_submit.json()["id"]
    assert client.post(
        f"/api/v1/approvals/organizations/{ka_org_id}/decision",
        headers=nat_hdr,
        json={"decision": "approved"},
    ).status_code == 200
    ka_admin = _login_with_password(
        client,
        email="ka@rollball.in",
        password="StrongPass123",
    )
    ka_hdr = _auth_header(ka_admin["access_token"])

    # 5. Club & District in MH must select MH State org -> MH State admin approves Club.
    club_user = _signup_and_verify(client, email_capture, email="puneclub@rollball.in")
    club_hdr = _auth_header(club_user["access_token"])

    # Cannot select National directly for a Club when MH State exists!
    bad_parent = client.post(
        "/api/v1/profiles/association",
        headers=club_hdr,
        json={
            "name": "Pune Rollball Club",
            "org_type_code": "club",
            "state_id": mh_state["id"],
            "parent_org_id": nat_org_id,
            "contact_email": "pune@club.in",
        },
    )
    assert bad_parent.status_code == 422

    club_submit = client.post(
        "/api/v1/profiles/association",
        headers=club_hdr,
        json={
            "name": "Pune Rollball Club",
            "org_type_code": "club",
            "state_id": mh_state["id"],
            "parent_org_id": mh_org_id,
            "city": "Pune",
            "contact_email": "pune@club.in",
        },
    )
    assert club_submit.status_code == 201
    club_org_id = club_submit.json()["id"]

    # Cross-org isolation: Karnataka State Admin CANNOT approve Pune Club (403).
    assert client.post(
        f"/api/v1/approvals/organizations/{club_org_id}/decision",
        headers=ka_hdr,
        json={"decision": "approved"},
    ).status_code == 403

    # District org in MH: reject -> resubmit -> State approves.
    dist_user = _signup_and_verify(client, email_capture, email="punedist@rollball.in")
    dist_hdr = _auth_header(dist_user["access_token"])
    dist_submit = client.post(
        "/api/v1/profiles/association",
        headers=dist_hdr,
        json={
            "name": "Pune District Rollball",
            "org_type_code": "district",
            "state_id": mh_state["id"],
            "parent_org_id": mh_org_id,
            "contact_email": "dist@rollball.in",
        },
    )
    assert dist_submit.status_code == 201
    dist_org_id = dist_submit.json()["id"]

    mh_login = _login_with_password(
        client,
        email="mh@rollball.in",
        password="StrongPass123",
    )
    mh_hdr = _auth_header(mh_login["access_token"])
    assert (
        client.post(
            f"/api/v1/approvals/organizations/{dist_org_id}/decision",
            headers=mh_hdr,
            json={"decision": "rejected", "reason": "Include full association name"},
        ).status_code
        == 200
    )
    dist_resubmit = client.put(
        f"/api/v1/profiles/association/{dist_org_id}",
        headers=dist_hdr,
        json={
            "name": "Pune District Rollball Association",
            "org_type_code": "district",
            "state_id": mh_state["id"],
            "parent_org_id": mh_org_id,
            "contact_email": "dist@rollball.in",
        },
    )
    assert dist_resubmit.status_code == 200
    assert dist_resubmit.json()["verification_status"] == "pending"
    assert (
        client.post(
            f"/api/v1/approvals/organizations/{dist_org_id}/decision",
            headers=mh_hdr,
            json={"decision": "approved"},
        ).status_code
        == 200
    )

    assert client.post(
        f"/api/v1/approvals/organizations/{club_org_id}/decision",
        headers=mh_hdr,
        json={"decision": "approved"},
    ).status_code == 200

    # Directory lists MH verified orgs for player/coach dropdown.
    dir_res = client.get(f"/api/v1/directory/organizations?state_id={mh_state['id']}")
    assert dir_res.status_code == 200
    dir_ids = {item["id"] for item in dir_res.json()}
    assert {mh_org_id, club_org_id}.issubset(dir_ids)

    # 6. Player submits Rollball profile with height/weight/lefty/positions + minor consent check.
    player_user = _signup_and_verify(client, email_capture, email="aarav@player.in")
    player_hdr = _auth_header(player_user["access_token"])

    minor_dob = (date.today() - timedelta(days=365 * 15)).isoformat()
    minor_missing_consent = client.put(
        "/api/v1/profiles/player",
        headers=player_hdr,
        json={
            "full_name": "Aarav Deshmukh",
            "date_of_birth": minor_dob,
            "gender": "male",
            "height_cm": 168.5,
            "weight_kg": 56.0,
            "dominant_side": "lefty",
            "playing_positions": ["forward", "snatcher"],
            "primary_position": "forward",
            "state_id": mh_state["id"],
            "approver_org_id": club_org_id,
        },
    )
    assert minor_missing_consent.status_code == 422

    # Player cannot select a National org directly as approver (422 M-4).
    player_bad_org = client.put(
        "/api/v1/profiles/player",
        headers=player_hdr,
        json={
            "full_name": "Aarav Deshmukh",
            "date_of_birth": minor_dob,
            "gender": "male",
            "height_cm": 168.5,
            "weight_kg": 56.0,
            "dominant_side": "lefty",
            "playing_positions": ["forward", "snatcher"],
            "primary_position": "forward",
            "state_id": mh_state["id"],
            "approver_org_id": nat_org_id,
        },
    )
    assert player_bad_org.status_code == 422

    player_save = client.put(
        "/api/v1/profiles/player",
        headers=player_hdr,
        json={
            "full_name": "Aarav Deshmukh",
            "date_of_birth": minor_dob,
            "gender": "male",
            "height_cm": 168.5,
            "weight_kg": 56.0,
            "dominant_side": "lefty",
            "playing_positions": ["forward", "snatcher"],
            "primary_position": "forward",
            "jersey_number": 10,
            "guardian_name": "Sanjay Deshmukh",
            "guardian_consent": True,
            "state_id": mh_state["id"],
            "approver_org_id": club_org_id,
        },
    )
    assert player_save.status_code == 200, player_save.text
    player_id = player_save.json()["id"]
    assert player_save.json()["is_minor"] is True
    assert player_save.json()["dominant_side"] == "lefty"
    assert player_save.json()["verification_status"] == "pending"

    # Cross-org admin (KA) cannot approve MH player (403).
    assert client.post(
        f"/api/v1/approvals/profiles/player/{player_id}/decision",
        headers=ka_hdr,
        json={"decision": "approved"},
    ).status_code == 403

    # Club admin approves Player.
    club_login = _login_with_password(
        client,
        email="puneclub@rollball.in",
        password="StrongPass123",
    )
    club_hdr = _auth_header(club_login["access_token"])
    queue = client.get("/api/v1/approvals/queue", headers=club_hdr).json()
    assert any(p["id"] == player_id for p in queue["players"])

    assert client.post(
        f"/api/v1/approvals/profiles/player/{player_id}/decision",
        headers=club_hdr,
        json={"decision": "approved"},
    ).status_code == 200

    # Verify /profiles/me and role deactivation when a verified player edits profile (M-3).
    me_before = client.get("/api/v1/auth/me", headers=player_hdr).json()
    assert any(r["role_code"] == "player" for r in me_before["roles"])
    my_profiles = client.get("/api/v1/profiles/me", headers=player_hdr).json()
    assert my_profiles["player_profile"]["verification_status"] == "verified"

    reedit = client.put(
        "/api/v1/profiles/player",
        headers=player_hdr,
        json={
            "full_name": "Aarav Deshmukh",
            "date_of_birth": minor_dob,
            "gender": "male",
            "height_cm": 170.0,
            "weight_kg": 58.0,
            "dominant_side": "lefty",
            "playing_positions": ["forward", "snatcher"],
            "primary_position": "forward",
            "jersey_number": 11,
            "guardian_name": "Sanjay Deshmukh",
            "guardian_consent": True,
            "state_id": mh_state["id"],
            "approver_org_id": club_org_id,
        },
    )
    assert reedit.status_code == 200
    assert reedit.json()["verification_status"] == "pending"
    me_after = client.get("/api/v1/auth/me", headers=player_hdr).json()
    assert not any(r["role_code"] == "player" for r in me_after["roles"])

    # 7. Coach profile approved via ancestor hierarchy (State org overrides Club approver).
    coach_user = _signup_and_verify(client, email_capture, email="meera@coach.in")
    coach_hdr = _auth_header(coach_user["access_token"])
    coach_save = client.put(
        "/api/v1/profiles/coach",
        headers=coach_hdr,
        json={
            "full_name": "Meera Kulkarni",
            "experience_years": 7,
            "certifications": "NIS Rollball Level 2",
            "specialization": "Goalie & Defense",
            "state_id": mh_state["id"],
            "approver_org_id": club_org_id,
        },
    )
    assert coach_save.status_code == 200
    coach_id = coach_save.json()["id"]

    # Reject without reason -> 422; reject with reason -> rejected; State approves on resubmit.
    assert client.post(
        f"/api/v1/approvals/profiles/coach/{coach_id}/decision",
        headers=mh_hdr,
        json={"decision": "rejected", "reason": ""},
    ).status_code == 422

    assert client.post(
        f"/api/v1/approvals/profiles/coach/{coach_id}/decision",
        headers=mh_hdr,
        json={"decision": "rejected", "reason": "Add certification number"},
    ).status_code == 200

    resubmit_coach = client.put(
        "/api/v1/profiles/coach",
        headers=coach_hdr,
        json={
            "full_name": "Meera Kulkarni",
            "experience_years": 7,
            "certifications": "NIS Rollball Level 2 #4419",
            "specialization": "Goalie & Defense",
            "state_id": mh_state["id"],
            "approver_org_id": club_org_id,
        },
    )
    assert resubmit_coach.status_code == 200
    assert resubmit_coach.json()["verification_status"] == "pending"

    # MH State (parent of Pune Club) exercises hierarchical override approval!
    state_override = client.post(
        f"/api/v1/approvals/profiles/coach/{coach_id}/decision",
        headers=mh_hdr,
        json={"decision": "approved"},
    )
    assert state_override.status_code == 200
    assert state_override.json()["verification_status"] == "verified"

    # Verify audit trail & verification decisions recorded.
    assert db_session.query(VerificationDecision).count() >= 6
    assert db_session.query(AuditLog).count() >= 10
    assert isinstance(uuid.UUID(player_id), uuid.UUID)
    assert isinstance(State.__tablename__, str)


def test_day1_bootstrap_routes_to_super_admin_and_context_switch(
    client: TestClient,
    db_session: Session,
    email_capture: CapturingEmailSender,
    rate_limiter: MemoryRateLimiter,
) -> None:
    del rate_limiter
    seed_super_admin(
        db_session,
        email="root@athletic360.local",
        password="SuperAdminPass123",
        display_name="Root Admin",
    )
    super_sess = _login_with_password(
        client,
        email="root@athletic360.local",
        password="SuperAdminPass123",
    )
    super_hdr = _auth_header(super_sess["access_token"])

    states = client.get("/api/v1/directory/states").json()
    dl_state = next(s for s in states if s["code"] == "DL")

    # Day-1: No verified State org exists in Delhi -> Club routes to Super Admin bootstrap!
    club_sess = _signup_and_verify(client, email_capture, email="dlclub@example.com")
    club_hdr = _auth_header(club_sess["access_token"])
    club_submit = client.post(
        "/api/v1/profiles/association",
        headers=club_hdr,
        json={
            "name": "Delhi Rollball Club",
            "org_type_code": "club",
            "state_id": dl_state["id"],
            "contact_email": "dl@club.in",
        },
    )
    assert club_submit.status_code == 201
    assert "Super Admin" in club_submit.json()["approver_label"]
    club_id = club_submit.json()["id"]

    # Super Admin approves Day-1 bootstrap club.
    assert (
        client.post(
            f"/api/v1/approvals/organizations/{club_id}/decision",
            headers=super_hdr,
            json={"decision": "approved"},
        ).status_code
        == 200
    )

    # Context switch check: club admin can switch to club_admin, rejected on super_admin!
    assert (
        client.post(
            "/api/v1/auth/context",
            headers=club_hdr,
            json={"role_code": "club_admin", "organization_id": club_id},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/auth/context",
            headers=club_hdr,
            json={"role_code": "super_admin", "organization_id": None},
        ).status_code
        == 403
    )


def test_logging_redacts_otp_and_pii_fields() -> None:
    formatter = RedactingJsonFormatter()
    record = logging.LogRecord(
        name="auth.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="OTP dispatch for player@example.com",
        args=(),
        exc_info=None,
    )
    record.extra_data = {
        "otp_code": "123456",
        "challenge_token": "secret-challenge-xyz",
        "guardian_name": "Parent Name",
        "phone": "+919999999999",
    }
    output = formatter.format(record)
    assert "123456" not in output
    assert "secret-challenge-xyz" not in output
    assert "Parent Name" not in output
    assert "+919999999999" not in output
    assert "player@example.com" not in output


def test_dev_cors_allows_local_and_lan_preflight_on_health(client: TestClient) -> None:
    for origin in (
        "http://localhost:8081",
        "http://127.0.0.1:19006",
        "http://192.168.1.25:8081",
    ):
        preflight = client.options(
            "/health",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "Content-Type, Cache-Control",
            },
        )
        assert preflight.status_code == 200, f"CORS preflight failed for {origin}"
        assert preflight.headers.get("access-control-allow-origin") == origin

    blocked = client.options(
        "/health",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert blocked.status_code == 400


def test_super_admin_international_tournaments_rbac_and_lifecycle(
    client: TestClient,
    db_session: Session,
    email_capture: CapturingEmailSender,
) -> None:
    seed_super_admin(
        db_session,
        email="superadmin.tourney@athletic360.local",
        password="SuperAdminPass123",
        display_name="Platform Super Admin",
    )
    super_login = _login_with_password(
        client,
        email="superadmin.tourney@athletic360.local",
        password="SuperAdminPass123",
    )
    super_hdr = _auth_header(super_login["access_token"])

    regular_user = _signup_and_verify(client, email_capture, email="player.tourney@rollball.in")
    regular_hdr = _auth_header(regular_user["access_token"])

    # Non-super-admin cannot create international tournaments (403).
    assert (
        client.post(
            "/api/v1/tournaments",
            headers=regular_hdr,
            json={
                "title": "Unauthorized World Cup",
                "host_location": "Pune, India",
                "start_date": "2027-01-10",
                "end_date": "2027-01-15",
            },
        ).status_code
        == 403
    )

    # Invalid date order rejected (422).
    assert (
        client.post(
            "/api/v1/tournaments",
            headers=super_hdr,
            json={
                "title": "Invalid Dates Cup",
                "host_location": "Pune, India",
                "start_date": "2027-01-20",
                "end_date": "2027-01-10",
            },
        ).status_code
        == 422
    )

    draft_res = client.post(
        "/api/v1/tournaments",
        headers=super_hdr,
        json={
            "title": "Rollball World Cup 2027",
            "host_location": "Dubai, UAE",
            "start_date": "2027-02-01",
            "end_date": "2027-02-07",
            "registration_deadline": "2027-01-15",
            "description": "Senior International Rollball Championship",
            "status": "draft",
        },
    )
    assert draft_res.status_code == 201, draft_res.text
    tourney_id = draft_res.json()["id"]
    assert draft_res.json()["level"] == "international"
    assert draft_res.json()["status"] == "draft"

    # Regular user cannot see draft tournaments yet.
    assert len(client.get("/api/v1/tournaments", headers=regular_hdr).json()) == 0
    assert len(client.get("/api/v1/tournaments", headers=super_hdr).json()) == 1

    # Regular user cannot update tournament status.
    assert (
        client.patch(
            f"/api/v1/tournaments/{tourney_id}/status",
            headers=regular_hdr,
            json={"status": "published"},
        ).status_code
        == 403
    )

    # Super Admin publishes tournament -> visible to regular users.
    pub_res = client.patch(
        f"/api/v1/tournaments/{tourney_id}/status",
        headers=super_hdr,
        json={"status": "published"},
    )
    assert pub_res.status_code == 200
    assert pub_res.json()["status"] == "published"
    assert len(client.get("/api/v1/tournaments", headers=regular_hdr).json()) == 1
