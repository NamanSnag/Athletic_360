"""Idempotent Super Admin account seeder configured via environment variables."""

import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.modules.auth.models import AccountCredential, User
from app.modules.auth.schemas import normalize_and_validate_email, validate_password_strength
from app.modules.authz.service import ROLE_SUPER_ADMIN, assign_role


def seed_super_admin(db: Session, *, email: str, password: str, display_name: str) -> User:
    """Create or update the Super Admin user and ensure active super_admin role."""
    normalized_email = normalize_and_validate_email(email)
    validate_password_strength(password)

    user = db.scalar(
        select(User).where(User.email == normalized_email, User.is_deleted.is_(False))
    )
    password_hash = hash_password(password)

    if user is None:
        user = User(
            email=normalized_email,
            display_name=display_name.strip(),
            is_email_verified=True,
            status="active",
        )
        db.add(user)
        db.flush()
        db.add(AccountCredential(user_id=user.id, password_hash=password_hash))
    else:
        user.display_name = display_name.strip()
        user.is_email_verified = True
        user.status = "active"
        cred = db.scalar(
            select(AccountCredential).where(AccountCredential.user_id == user.id)
        )
        if cred is None:
            db.add(AccountCredential(user_id=user.id, password_hash=password_hash))
        else:
            cred.password_hash = password_hash

    assign_role(db, user_id=user.id, role_code=ROLE_SUPER_ADMIN, organization_id=None)
    db.commit()
    db.refresh(user)
    return user


def main() -> None:
    """Read SEED_SUPER_ADMIN_* env vars and seed the Super Admin account."""
    settings = get_settings()
    if not settings.seed_super_admin_email or not settings.seed_super_admin_password:
        print(
            "SEED_SUPER_ADMIN_EMAIL and SEED_SUPER_ADMIN_PASSWORD must be set in .env.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    with SessionLocal() as db:
        seed_super_admin(
            db,
            email=settings.seed_super_admin_email,
            password=settings.seed_super_admin_password,
            display_name=settings.seed_super_admin_name,
        )
        print("Super Admin account seeded successfully.")


if __name__ == "__main__":
    main()
