"""
Shared test fixtures.
Uses an in-memory SQLite DB so tests are isolated and fast.
"""
import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session

from app.database import Base, get_db
from app.main import app
from app.models import Identity, Permission, BehaviorEvent
from app.models.identity import IdentityType, IdentitySource, IdentityStatus
from app.models.permission import PermissionEffect
from app.models.event import EventResult

TEST_DB_URL = "sqlite:///:memory:"

engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, _):
    dbapi_conn.execute("PRAGMA foreign_keys=ON")


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def create_tables():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db() -> Session:
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def client(db: Session) -> TestClient:
    def _override_get_db():
        yield db

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ── Reusable identity factories ────────────────────────────────────────────────

def make_identity(
    db: Session,
    name: str = "test-svc",
    identity_type: IdentityType = IdentityType.service_account,
    source: IdentitySource = IdentitySource.aws_iam,
    status: IdentityStatus = IdentityStatus.active,
    risk_score: float = 0.0,
    tags: list[str] | None = None,
    last_active_days_ago: int | None = 30,
) -> Identity:
    last_active = datetime.utcnow() - timedelta(days=last_active_days_ago) if last_active_days_ago else None
    identity = Identity(
        name=name,
        display_name=name,
        type=identity_type,
        source=source,
        status=status,
        risk_score=risk_score,
        tags=tags or [],
        last_active_at=last_active,
        created_at=datetime.utcnow() - timedelta(days=180),
    )
    db.add(identity)
    db.flush()
    return identity


def make_permission(
    db: Session,
    identity: Identity,
    action: str = "s3:GetObject",
    resource: str = "arn:aws:s3:::test-bucket",
    sensitivity: str = "low",
    is_stale: bool = False,
    is_wildcard: bool = False,
    use_count_90d: int = 10,
) -> Permission:
    perm = Permission(
        identity_id=identity.id,
        resource=resource,
        action=action,
        effect=PermissionEffect.allow,
        sensitivity=sensitivity,
        is_stale=is_stale,
        is_wildcard=is_wildcard,
        use_count_90d=use_count_90d,
        granted_at=datetime.utcnow() - timedelta(days=90),
        last_used_at=datetime.utcnow() - timedelta(days=100) if is_stale else datetime.utcnow() - timedelta(days=5),
    )
    db.add(perm)
    db.flush()
    return perm


def make_event(
    db: Session,
    identity: Identity,
    hours_ago: float = 1.0,
    result: EventResult = EventResult.success,
    anomaly_score: float = 0.1,
    region: str = "us-east-1",
) -> BehaviorEvent:
    evt = BehaviorEvent(
        identity_id=identity.id,
        timestamp=datetime.utcnow() - timedelta(hours=hours_ago),
        event_type="api_call",
        action="s3:GetObject",
        resource="arn:aws:s3:::test-bucket",
        result=result,
        source_ip="10.0.1.1",
        cloud_provider="aws",
        region=region,
        anomaly_score=anomaly_score,
        context={},
    )
    db.add(evt)
    db.flush()
    return evt
