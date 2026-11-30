# app/api/v1/endpoints/auth.py

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import get_current_user
from app.db.dependencies import get_sql_db
from app.schemas.user import UserCreate, UserResponse
from app.schemas.auth import LoginRequest, TokenResponse
from app.services.auth_service import (
    register_user,
    authenticate_user,
    UserAlreadyExistsError,
    InvalidCredentialsError,
    InactiveUserError,
)


router = APIRouter(tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    user_data: UserCreate,
    connection=Depends(get_sql_db),
):
    """Register a new user in Azure SQL."""

    try:
        return register_user(
            user_data.model_dump(),
            connection,
        )

    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    credentials: LoginRequest,
    connection=Depends(get_sql_db),
):
    """Authenticate a user against Azure SQL and return a JWT."""

    try:
        return authenticate_user(
            email=str(credentials.email),
            password=credentials.password,
            connection=connection,
        )

    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    except InactiveUserError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.get(
    "/me",
    response_model=UserResponse,
)
def read_current_user(
    current_user: dict = Depends(get_current_user),
):
    """Return the currently authenticated SQL user."""

    return current_user