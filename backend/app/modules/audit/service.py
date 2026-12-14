"""Audit log and verification decision persistence helpers."""

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.security import hmac_sha256_hex
from app.modules.audit.models import AuditLog, VerificationDecision


def record_audit_event(
    db: Session,
    *,
    actor_user_id: uuid.UUID | None,
    action: str,
    resource_type: str,
    resource_id: str,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    """Append an immutable audit log entry with a keyed HMAC actor pseudonym."""
    pseudonym_input = str(actor_user_id) if actor_user_id else "anonymous"
    entry = AuditLog(
        actor_user_id=actor_user_id,
        actor_pseudonym=hmac_sha256_hex(pseudonym_input),
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        metadata_json=metadata,
    )
    db.add(entry)
    return entry


def record_verification_decision(
    db: Session,
    *,
    target_type: str,
    target_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    actor_org_id: uuid.UUID | None,
    decision: str,
    reason: str | None = None,
) -> VerificationDecision:
    """Append an immutable verification decision record."""
    record = VerificationDecision(
        target_type=target_type,
        target_id=target_id,
        actor_user_id=actor_user_id,
        actor_org_id=actor_org_id,
        decision=decision,
        reason=reason,
    )
    db.add(record)
    return record
