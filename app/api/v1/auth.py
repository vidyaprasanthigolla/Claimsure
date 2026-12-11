from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.dependencies import get_client_ip, get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.user import (
    PasswordChange,
    ProfileUpdate,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new customer account",
)
def register(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    return AuthService(db).register(payload, ip_address=get_client_ip(request))


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate with JSON credentials and obtain a JWT",
)
def login_json(
    payload: UserLogin,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    return AuthService(db).login(
        payload.email, payload.password, ip_address=get_client_ip(request)
    )


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="OAuth2 password flow token endpoint for Swagger UI Authorize",
)
def login_oauth2(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    return AuthService(db).login(
        form_data.username, form_data.password, ip_address=get_client_ip(request)
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the currently authenticated user's profile",
)
def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.put(
    "/me",
    response_model=UserResponse,
    summary="Update the currently authenticated user's profile",
)
def update_current_user(
    payload: ProfileUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    return AuthService(db).update_profile(
        current_user, payload, ip_address=get_client_ip(request)
    )


@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change the authenticated user's password",
)
def change_password(
    payload: PasswordChange,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    AuthService(db).change_password(
        current_user, payload, ip_address=get_client_ip(request)
    )
    return MessageResponse(message="Password updated successfully.")


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Record user logout event in audit logs",
)
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    AuthService(db).logout(current_user, ip_address=get_client_ip(request))
    return MessageResponse(message="Logged out successfully.")
