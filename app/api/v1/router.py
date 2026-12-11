from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    assignments,
    auth,
    claims,
    customer_policies,
    documents,
    notifications,
    policies,
    reports,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(policies.router)
api_router.include_router(customer_policies.router)
api_router.include_router(claims.router)
api_router.include_router(documents.router)
api_router.include_router(assignments.router)
api_router.include_router(notifications.router)
api_router.include_router(reports.router)
