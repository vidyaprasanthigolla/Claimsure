"""Development seed utility to populate initial demo users, policies, and sample claims."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import os

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import (
    Claim,
    ClaimHistory,
    ClaimStatus,
    ClaimType,
    CustomerPolicy,
    CustomerPolicyStatus,
    Policy,
    PolicyCategory,
    User,
    UserRole,
)


def _get_or_create_user(
    db, *, email: str, full_name: str, phone: str, password: str, role: UserRole
) -> User:
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(
            email=email,
            full_name=full_name,
            phone=phone,
            hashed_password=hash_password(password),
            role=role,
            is_active=True,
        )
        db.add(user)
        db.flush()
    return user


def seed_demo_data() -> None:
    db = SessionLocal()
    try:
        admin = _get_or_create_user(
            db,
            email=os.getenv("SEED_ADMIN_EMAIL", "admin@claimsure.example.com"),
            full_name="System Administrator",
            phone="+1-555-0100",
            password=os.getenv("SEED_ADMIN_PASSWORD", "AdminPass123"),
            role=UserRole.ADMIN,
        )
        reviewer = _get_or_create_user(
            db,
            email=os.getenv("SEED_REVIEWER_EMAIL", "reviewer@claimsure.example.com"),
            full_name="Alex Rivera",
            phone="+1-555-0101",
            password=os.getenv("SEED_REVIEWER_PASSWORD", "ReviewerPass123"),
            role=UserRole.REVIEWER,
        )
        customer1 = _get_or_create_user(
            db,
            email=os.getenv("SEED_CUSTOMER_EMAIL", "customer@claimsure.example.com"),
            full_name="Jordan Taylor",
            phone="+1-555-0102",
            password=os.getenv("SEED_CUSTOMER_PASSWORD", "CustomerPass123"),
            role=UserRole.CUSTOMER,
        )
        customer2 = _get_or_create_user(
            db,
            email=os.getenv("SEED_CUSTOMER2_EMAIL", "customer2@claimsure.example.com"),
            full_name="Morgan Lee",
            phone="+1-555-0103",
            password=os.getenv("SEED_CUSTOMER2_PASSWORD", "CustomerPass123"),
            role=UserRole.CUSTOMER,
        )

        health_policy = db.query(Policy).filter(Policy.policy_code == "HLT-GOLD-2026").first()
        if not health_policy:
            health_policy = Policy(
                policy_code="HLT-GOLD-2026",
                name="Gold Health Shield",
                category=PolicyCategory.HEALTH,
                description="Comprehensive medical and hospitalization demonstration policy.",
                coverage_limit=Decimal("50000.00"),
                deductible_amount=Decimal("500.00"),
                premium_amount=Decimal("1200.00"),
                duration_days=365,
                allowed_claim_types=[
                    ClaimType.MEDICAL.value,
                    ClaimType.HOSPITALIZATION.value,
                    ClaimType.ACCIDENT.value,
                ],
                eligibility_rules={
                    "min_days_active": 0,
                    "max_claims_per_policy": 10,
                    "require_documents": False,
                },
                is_active=True,
            )
            db.add(health_policy)
            db.flush()

        auto_policy = db.query(Policy).filter(Policy.policy_code == "AUTO-PLUS-2026").first()
        if not auto_policy:
            auto_policy = Policy(
                policy_code="AUTO-PLUS-2026",
                name="Auto Collision Plus",
                category=PolicyCategory.AUTO,
                description="Comprehensive vehicle accident and theft protection.",
                coverage_limit=Decimal("30000.00"),
                deductible_amount=Decimal("500.00"),
                premium_amount=Decimal("950.00"),
                duration_days=365,
                allowed_claim_types=[
                    ClaimType.ACCIDENT.value,
                    ClaimType.THEFT.value,
                    ClaimType.PROPERTY_DAMAGE.value,
                ],
                eligibility_rules={
                    "min_days_active": 0,
                    "max_claims_per_policy": 5,
                    "require_documents": False,
                },
                is_active=True,
            )
            db.add(auto_policy)
            db.flush()

        today = date.today()
        cp1 = db.query(CustomerPolicy).filter(CustomerPolicy.policy_number == "POL-DEMO-0001").first()
        if not cp1:
            cp1 = CustomerPolicy(
                policy_number="POL-DEMO-0001",
                customer_id=customer1.id,
                policy_id=health_policy.id,
                start_date=today - timedelta(days=30),
                expiry_date=today + timedelta(days=335),
                status=CustomerPolicyStatus.ACTIVE,
            )
            db.add(cp1)
            db.flush()

        cp2 = db.query(CustomerPolicy).filter(CustomerPolicy.policy_number == "POL-DEMO-0002").first()
        if not cp2:
            cp2 = CustomerPolicy(
                policy_number="POL-DEMO-0002",
                customer_id=customer2.id,
                policy_id=auto_policy.id,
                start_date=today - timedelta(days=45),
                expiry_date=today + timedelta(days=320),
                status=CustomerPolicyStatus.ACTIVE,
            )
            db.add(cp2)
            db.flush()

        now = datetime.now(timezone.utc)
        claim1 = db.query(Claim).filter(Claim.claim_number == "CLM-DEMO-0001").first()
        if not claim1:
            claim1 = Claim(
                claim_number="CLM-DEMO-0001",
                customer_id=customer1.id,
                customer_policy_id=cp1.id,
                assigned_reviewer_id=reviewer.id,
                claim_type=ClaimType.MEDICAL,
                title="Outpatient Diagnostic & Specialist Consultation",
                incident_location="Downtown Medical Center",
                claimed_amount=Decimal("1250.00"),
                incident_date=today - timedelta(days=5),
                description="Outpatient specialist consultation and diagnostic imaging following acute injury.",
                status=ClaimStatus.UNDER_REVIEW,
                eligibility_passed=True,
                eligibility_summary={"eligible": True, "outcomes": []},
                submitted_at=now - timedelta(days=3),
            )
            db.add(claim1)
            db.flush()
            db.add(
                ClaimHistory(
                    claim_id=claim1.id,
                    changed_by_id=customer1.id,
                    from_status=None,
                    to_status=ClaimStatus.SUBMITTED.value,
                    action="CLAIM_SUBMITTED",
                    comment="Initial claim submission.",
                )
            )
            db.add(
                ClaimHistory(
                    claim_id=claim1.id,
                    changed_by_id=admin.id,
                    from_status=ClaimStatus.SUBMITTED.value,
                    to_status=ClaimStatus.UNDER_REVIEW.value,
                    action="CLAIM_ASSIGNED",
                    comment=f"Assigned to reviewer {reviewer.full_name}.",
                )
            )

        claim2 = db.query(Claim).filter(Claim.claim_number == "CLM-DEMO-0002").first()
        if not claim2:
            claim2 = Claim(
                claim_number="CLM-DEMO-0002",
                customer_id=customer2.id,
                customer_policy_id=cp2.id,
                assigned_reviewer_id=reviewer.id,
                claim_type=ClaimType.ACCIDENT,
                title="Minor Rear-End Bumper Repair",
                incident_location="5th Ave & Main St",
                claimed_amount=Decimal("2400.00"),
                approved_amount=Decimal("2400.00"),
                incident_date=today - timedelta(days=12),
                description="Minor rear-end collision requiring bumper replacement and paintwork.",
                status=ClaimStatus.APPROVED,
                eligibility_passed=True,
                eligibility_summary={"eligible": True, "outcomes": []},
                reviewer_notes="Estimate verified against policy coverage.",
                submitted_at=now - timedelta(days=10),
                reviewed_at=now - timedelta(days=8),
            )
            db.add(claim2)
            db.flush()
            db.add(
                ClaimHistory(
                    claim_id=claim2.id,
                    changed_by_id=customer2.id,
                    from_status=None,
                    to_status=ClaimStatus.SUBMITTED.value,
                    action="CLAIM_SUBMITTED",
                    comment="Initial claim submission.",
                )
            )
            db.add(
                ClaimHistory(
                    claim_id=claim2.id,
                    changed_by_id=reviewer.id,
                    from_status=ClaimStatus.UNDER_REVIEW.value,
                    to_status=ClaimStatus.APPROVED.value,
                    action="CLAIM_APPROVED",
                    comment="Approved in full after verification.",
                )
            )

        db.commit()
        print("Seeded ClaimSure demo users, policies, and claims successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()
