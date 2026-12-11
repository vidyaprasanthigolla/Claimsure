"""Initial ClaimSure schema with 9 core tables

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-10 00:00:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("CUSTOMER", "REVIEWER", "ADMIN", name="user_role"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_index(op.f("ix_users_id"), "users", ["id"], unique=False)
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_role"), "users", ["role"], unique=False)
    op.create_index(op.f("ix_users_is_active"), "users", ["is_active"], unique=False)

    op.create_table(
        "policies",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("policy_code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column(
            "category",
            sa.Enum("HEALTH", "AUTO", "HOME", "LIFE", "TRAVEL", name="policy_category"),
            nullable=False,
        ),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("coverage_limit", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("deductible_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("premium_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("duration_days", sa.Integer(), nullable=False),
        sa.Column("allowed_claim_types", sa.JSON(), nullable=False),
        sa.Column("eligibility_rules", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("coverage_limit > 0", name=op.f("ck_policies_positive_coverage_limit")),
        sa.CheckConstraint("deductible_amount >= 0", name=op.f("ck_policies_non_negative_deductible")),
        sa.CheckConstraint("premium_amount > 0", name=op.f("ck_policies_positive_premium_amount")),
        sa.CheckConstraint("duration_days > 0", name=op.f("ck_policies_positive_duration_days")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_policies")),
        sa.UniqueConstraint("policy_code", name=op.f("uq_policies_policy_code")),
    )
    op.create_index(op.f("ix_policies_id"), "policies", ["id"], unique=False)
    op.create_index(op.f("ix_policies_policy_code"), "policies", ["policy_code"], unique=True)
    op.create_index(op.f("ix_policies_category"), "policies", ["category"], unique=False)
    op.create_index(op.f("ix_policies_is_active"), "policies", ["is_active"], unique=False)

    op.create_table(
        "customer_policies",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("policy_number", sa.String(length=64), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("policy_id", sa.Integer(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("expiry_date", sa.Date(), nullable=False),
        sa.Column("custom_coverage_limit", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column(
            "status",
            sa.Enum("ACTIVE", "EXPIRED", "CANCELLED", "SUSPENDED", name="customer_policy_status"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "expiry_date >= start_date",
            name=op.f("ck_customer_policies_valid_policy_period"),
        ),
        sa.CheckConstraint(
            "custom_coverage_limit IS NULL OR custom_coverage_limit > 0",
            name=op.f("ck_customer_policies_positive_custom_coverage_limit"),
        ),
        sa.ForeignKeyConstraint(
            ["customer_id"],
            ["users.id"],
            name=op.f("fk_customer_policies_customer_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["policy_id"],
            ["policies.id"],
            name=op.f("fk_customer_policies_policy_id_policies"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_customer_policies")),
        sa.UniqueConstraint("policy_number", name=op.f("uq_customer_policies_policy_number")),
    )
    op.create_index(op.f("ix_customer_policies_id"), "customer_policies", ["id"], unique=False)
    op.create_index(
        op.f("ix_customer_policies_policy_number"),
        "customer_policies",
        ["policy_number"],
        unique=True,
    )
    op.create_index(
        op.f("ix_customer_policies_customer_id"), "customer_policies", ["customer_id"], unique=False
    )
    op.create_index(
        op.f("ix_customer_policies_policy_id"), "customer_policies", ["policy_id"], unique=False
    )
    op.create_index(
        op.f("ix_customer_policies_start_date"), "customer_policies", ["start_date"], unique=False
    )
    op.create_index(
        op.f("ix_customer_policies_expiry_date"), "customer_policies", ["expiry_date"], unique=False
    )
    op.create_index(
        op.f("ix_customer_policies_status"), "customer_policies", ["status"], unique=False
    )

    op.create_table(
        "claims",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("claim_number", sa.String(length=64), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("customer_policy_id", sa.Integer(), nullable=False),
        sa.Column("assigned_reviewer_id", sa.Integer(), nullable=True),
        sa.Column(
            "claim_type",
            sa.Enum(
                "MEDICAL",
                "ACCIDENT",
                "PROPERTY_DAMAGE",
                "THEFT",
                "HOSPITALIZATION",
                "NATURAL_DISASTER",
                "OTHER",
                name="claim_type",
            ),
            nullable=False,
        ),
        sa.Column("claimed_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("approved_amount", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("incident_date", sa.Date(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "DRAFT",
                "SUBMITTED",
                "UNDER_REVIEW",
                "ADDITIONAL_INFO_REQUIRED",
                "RESUBMITTED",
                "APPROVED",
                "REJECTED",
                "CANCELLED",
                name="claim_status",
            ),
            nullable=False,
        ),
        sa.Column("eligibility_passed", sa.Boolean(), nullable=False),
        sa.Column("eligibility_summary", sa.JSON(), nullable=True),
        sa.Column("reviewer_notes", sa.Text(), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("claimed_amount > 0", name=op.f("ck_claims_positive_claimed_amount")),
        sa.CheckConstraint(
            "approved_amount IS NULL OR approved_amount >= 0",
            name=op.f("ck_claims_non_negative_approved_amount"),
        ),
        sa.ForeignKeyConstraint(
            ["assigned_reviewer_id"],
            ["users.id"],
            name=op.f("fk_claims_assigned_reviewer_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["customer_id"],
            ["users.id"],
            name=op.f("fk_claims_customer_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["customer_policy_id"],
            ["customer_policies.id"],
            name=op.f("fk_claims_customer_policy_id_customer_policies"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_claims")),
        sa.UniqueConstraint("claim_number", name=op.f("uq_claims_claim_number")),
    )
    op.create_index(op.f("ix_claims_id"), "claims", ["id"], unique=False)
    op.create_index(op.f("ix_claims_claim_number"), "claims", ["claim_number"], unique=True)
    op.create_index(op.f("ix_claims_customer_id"), "claims", ["customer_id"], unique=False)
    op.create_index(
        op.f("ix_claims_customer_policy_id"), "claims", ["customer_policy_id"], unique=False
    )
    op.create_index(
        op.f("ix_claims_assigned_reviewer_id"), "claims", ["assigned_reviewer_id"], unique=False
    )
    op.create_index(op.f("ix_claims_claim_type"), "claims", ["claim_type"], unique=False)
    op.create_index(op.f("ix_claims_incident_date"), "claims", ["incident_date"], unique=False)
    op.create_index(op.f("ix_claims_status"), "claims", ["status"], unique=False)
    op.create_index(op.f("ix_claims_created_at"), "claims", ["created_at"], unique=False)

    op.create_table(
        "claim_documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("claim_id", sa.Integer(), nullable=False),
        sa.Column("uploaded_by_id", sa.Integer(), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("stored_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("content_type", sa.String(length=120), nullable=False),
        sa.Column("file_extension", sa.String(length=20), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256_checksum", sa.String(length=64), nullable=False),
        sa.Column("document_type", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["claims.id"],
            name=op.f("fk_claim_documents_claim_id_claims"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by_id"],
            ["users.id"],
            name=op.f("fk_claim_documents_uploaded_by_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_claim_documents")),
        sa.UniqueConstraint("stored_filename", name=op.f("uq_claim_documents_stored_filename")),
    )
    op.create_index(op.f("ix_claim_documents_id"), "claim_documents", ["id"], unique=False)
    op.create_index(
        op.f("ix_claim_documents_claim_id"), "claim_documents", ["claim_id"], unique=False
    )
    op.create_index(
        op.f("ix_claim_documents_uploaded_by_id"),
        "claim_documents",
        ["uploaded_by_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_claim_documents_created_at"), "claim_documents", ["created_at"], unique=False
    )

    op.create_table(
        "claim_assignments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("claim_id", sa.Integer(), nullable=False),
        sa.Column("reviewer_id", sa.Integer(), nullable=False),
        sa.Column("assigned_by_id", sa.Integer(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("unassigned_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["assigned_by_id"],
            ["users.id"],
            name=op.f("fk_claim_assignments_assigned_by_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["claims.id"],
            name=op.f("fk_claim_assignments_claim_id_claims"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_id"],
            ["users.id"],
            name=op.f("fk_claim_assignments_reviewer_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_claim_assignments")),
    )
    op.create_index(op.f("ix_claim_assignments_id"), "claim_assignments", ["id"], unique=False)
    op.create_index(
        op.f("ix_claim_assignments_claim_id"), "claim_assignments", ["claim_id"], unique=False
    )
    op.create_index(
        op.f("ix_claim_assignments_reviewer_id"), "claim_assignments", ["reviewer_id"], unique=False
    )
    op.create_index(
        op.f("ix_claim_assignments_assigned_by_id"),
        "claim_assignments",
        ["assigned_by_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_claim_assignments_is_active"), "claim_assignments", ["is_active"], unique=False
    )
    op.create_index(
        op.f("ix_claim_assignments_assigned_at"), "claim_assignments", ["assigned_at"], unique=False
    )

    op.create_table(
        "claim_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("claim_id", sa.Integer(), nullable=False),
        sa.Column("changed_by_id", sa.Integer(), nullable=False),
        sa.Column("from_status", sa.String(length=40), nullable=True),
        sa.Column("to_status", sa.String(length=40), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["changed_by_id"],
            ["users.id"],
            name=op.f("fk_claim_history_changed_by_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["claims.id"],
            name=op.f("fk_claim_history_claim_id_claims"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_claim_history")),
    )
    op.create_index(op.f("ix_claim_history_id"), "claim_history", ["id"], unique=False)
    op.create_index(op.f("ix_claim_history_claim_id"), "claim_history", ["claim_id"], unique=False)
    op.create_index(
        op.f("ix_claim_history_changed_by_id"), "claim_history", ["changed_by_id"], unique=False
    )
    op.create_index(
        op.f("ix_claim_history_to_status"), "claim_history", ["to_status"], unique=False
    )
    op.create_index(
        op.f("ix_claim_history_created_at"), "claim_history", ["created_at"], unique=False
    )

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("claim_id", sa.Integer(), nullable=True),
        sa.Column(
            "notification_type",
            sa.Enum(
                "CLAIM_SUBMITTED",
                "REVIEWER_ASSIGNED",
                "ADDITIONAL_INFO_REQUIRED",
                "CLAIM_RESUBMITTED",
                "CLAIM_APPROVED",
                "CLAIM_REJECTED",
                "GENERAL",
                name="notification_type",
            ),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["claims.id"],
            name=op.f("fk_notifications_claim_id_claims"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_notifications_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notifications")),
    )
    op.create_index(op.f("ix_notifications_id"), "notifications", ["id"], unique=False)
    op.create_index(op.f("ix_notifications_user_id"), "notifications", ["user_id"], unique=False)
    op.create_index(op.f("ix_notifications_claim_id"), "notifications", ["claim_id"], unique=False)
    op.create_index(
        op.f("ix_notifications_notification_type"),
        "notifications",
        ["notification_type"],
        unique=False,
    )
    op.create_index(op.f("ix_notifications_is_read"), "notifications", ["is_read"], unique=False)
    op.create_index(
        op.f("ix_notifications_created_at"), "notifications", ["created_at"], unique=False
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("entity_type", sa.String(length=80), nullable=False),
        sa.Column("entity_id", sa.String(length=80), nullable=False),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_audit_logs_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_logs")),
    )
    op.create_index(op.f("ix_audit_logs_id"), "audit_logs", ["id"], unique=False)
    op.create_index(op.f("ix_audit_logs_user_id"), "audit_logs", ["user_id"], unique=False)
    op.create_index(op.f("ix_audit_logs_action"), "audit_logs", ["action"], unique=False)
    op.create_index(
        op.f("ix_audit_logs_entity_type"), "audit_logs", ["entity_type"], unique=False
    )
    op.create_index(op.f("ix_audit_logs_entity_id"), "audit_logs", ["entity_id"], unique=False)
    op.create_index(op.f("ix_audit_logs_request_id"), "audit_logs", ["request_id"], unique=False)
    op.create_index(op.f("ix_audit_logs_created_at"), "audit_logs", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("notifications")
    op.drop_table("claim_history")
    op.drop_table("claim_assignments")
    op.drop_table("claim_documents")
    op.drop_table("claims")
    op.drop_table("customer_policies")
    op.drop_table("policies")
    op.drop_table("users")
    sa.Enum(name="notification_type").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="claim_status").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="claim_type").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="customer_policy_status").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="policy_category").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="user_role").drop(op.get_bind(), checkfirst=True)
