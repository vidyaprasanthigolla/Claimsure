from __future__ import annotations

from collections.abc import Generator
from datetime import date, timedelta
from decimal import Decimal
import os
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings, settings
get_settings.cache_clear()
from app.core.logging import configure_logging
from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app, rate_limiter
from app.models import (
    Claim,
    ClaimStatus,
    ClaimType,
    CustomerPolicy,
    CustomerPolicyStatus,
    Policy,
    PolicyCategory,
    User,
    UserRole,
)

TEST_DATABASE_URL = "sqlite+pysqlite:///:memory:"


@pytest.fixture(scope="function")
def db_session(tmp_path: Path) -> Generator[Session, None, None]:
    """Create a fresh in-memory SQLite database and isolated temp upload/log dirs per test."""
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(
        bind=engine, autocommit=False, autoflush=False, class_=Session
    )

    upload_dir = tmp_path / "uploads"
    log_dir = tmp_path / "logs"
    upload_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    settings.UPLOAD_DIR = str(upload_dir)
    settings.LOG_DIR = str(log_dir)
    configure_logging(log_dir=log_dir, log_level="DEBUG")
    rate_limiter._hits.clear()

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide an HTTPX/FastAPI TestClient wired to the isolated test DB session."""

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def make_auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(subject=user.id, role=user.role.value)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_user(db_session: Session) -> User:
    user = User(
        email="admin@claimsure.example.com",
        full_name="Admin User",
        phone="+15550000001",
        hashed_password=hash_password("AdminPass123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def reviewer_user(db_session: Session) -> User:
    user = User(
        email="reviewer1@claimsure.example.com",
        full_name="Reviewer One",
        phone="+15550000002",
        hashed_password=hash_password("ReviewerPass123"),
        role=UserRole.REVIEWER,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def second_reviewer_user(db_session: Session) -> User:
    user = User(
        email="reviewer2@claimsure.example.com",
        full_name="Reviewer Two",
        phone="+15550000003",
        hashed_password=hash_password("ReviewerPass123"),
        role=UserRole.REVIEWER,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def customer_user(db_session: Session) -> User:
    user = User(
        email="customer1@claimsure.example.com",
        full_name="Customer One",
        phone="+15550000004",
        hashed_password=hash_password("CustomerPass123"),
        role=UserRole.CUSTOMER,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def other_customer_user(db_session: Session) -> User:
    user = User(
        email="customer2@claimsure.example.com",
        full_name="Customer Two",
        phone="+15550000005",
        hashed_password=hash_password("CustomerPass123"),
        role=UserRole.CUSTOMER,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def sample_policy(db_session: Session) -> Policy:
    policy = Policy(
        policy_code="HLT-STD-100",
        name="Standard Health Protection",
        category=PolicyCategory.HEALTH,
        description="Standard medical and accident demo policy.",
        coverage_limit=Decimal("10000.00"),
        deductible_amount=Decimal("250.00"),
        premium_amount=Decimal("600.00"),
        duration_days=365,
        allowed_claim_types=[
            ClaimType.MEDICAL.value,
            ClaimType.HOSPITALIZATION.value,
            ClaimType.ACCIDENT.value,
        ],
        eligibility_rules={
            "min_days_active": 0,
            "max_claims_per_policy": 5,
            "require_documents": False,
        },
        is_active=True,
    )
    db_session.add(policy)
    db_session.commit()
    db_session.refresh(policy)
    return policy


@pytest.fixture
def customer_policy(
    db_session: Session, customer_user: User, sample_policy: Policy
) -> CustomerPolicy:
    today = date.today()
    cp = CustomerPolicy(
        policy_number="POL-TEST-0001",
        customer_id=customer_user.id,
        policy_id=sample_policy.id,
        start_date=today - timedelta(days=30),
        expiry_date=today + timedelta(days=335),
        status=CustomerPolicyStatus.ACTIVE,
    )
    db_session.add(cp)
    db_session.commit()
    db_session.refresh(cp)
    return cp


@pytest.fixture
def submitted_claim(
    db_session: Session, customer_user: User, customer_policy: CustomerPolicy
) -> Claim:
    claim = Claim(
        claim_number="CLM-TEST-0001",
        customer_id=customer_user.id,
        customer_policy_id=customer_policy.id,
        claim_type=ClaimType.MEDICAL,
        claimed_amount=Decimal("1500.00"),
        incident_date=date.today() - timedelta(days=2),
        description="Emergency outpatient diagnostic procedure and clinic visit.",
        status=ClaimStatus.SUBMITTED,
        eligibility_passed=True,
        eligibility_summary={"eligible": True, "outcomes": []},
    )
    db_session.add(claim)
    db_session.commit()
    db_session.refresh(claim)
    return claim
