"""Shared Pytest fixtures using an isolated SQLite database."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.seed_data import INDIA_STATES, ORGANIZATION_TYPES, ROLES, parse_uuid
from app.main import app
from app.modules.authz.models import Role
from app.modules.organizations.models import OrganizationType, State
from app.modules.sports_engine.models import Sport


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSessionLocal()
    session.add_all(
        [
            Sport(code="rollball", name="Rollball", is_active=True, rule_version="pending-signoff"),
            Sport(code="kabaddi", name="Kabaddi", is_active=False, rule_version="unconfigured"),
        ]
    )
    session.add_all(
        [
            State(id=parse_uuid(sid), country_code="IN", code=code, name=name)
            for sid, code, name in INDIA_STATES
        ]
    )
    session.add_all(
        [
            OrganizationType(
                id=parse_uuid(oid),
                code=code,
                name=name,
                hierarchy_rank=rank,
                approver_type_code=approver_code,
            )
            for oid, code, name, rank, approver_code in ORGANIZATION_TYPES
        ]
    )
    session.add_all(
        [
            Role(id=parse_uuid(rid), code=code, name=name, scope_type=scope_type)
            for rid, code, name, scope_type in ROLES
        ]
    )
    session.commit()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session: Session) -> TestClient:
    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
