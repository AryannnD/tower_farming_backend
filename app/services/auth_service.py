# app/services/auth_service.py

import pyodbc

from app.core.config import settings
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.repositories.user_repository import UserRepository


class UserAlreadyExistsError(Exception):
    """Raised when a user email is already registered."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials are incorrect."""


class InactiveUserError(Exception):
    """Raised when an inactive user attempts to log in."""


def register_user(user_data: dict, connection) -> dict:
    """Register a new user in Azure SQL Server."""

    repository = UserRepository(connection)

    full_name = user_data["full_name"].strip()
    email = str(user_data["email"]).strip().lower()
    phone = user_data.get("phone")

    if repository.email_exists(email):
        raise UserAlreadyExistsError("Email is already registered.")

    password_hash = hash_password(user_data["password"])

    try:
        created_user = repository.create_user(
            full_name=full_name,
            email=email,
            password_hash=password_hash,
            phone=phone,
        )

    except pyodbc.IntegrityError as exc:
        connection.rollback()

        if repository.email_exists(email):
            raise UserAlreadyExistsError(
                "Email is already registered."
            ) from exc

        raise

    return {
        "id": str(created_user["UserID"]),
        "full_name": created_user["FullName"],
        "email": created_user["Email"],
        "phone": created_user["Phone"],
        "role": "viewer",
        "is_active": bool(created_user["IsActive"]),
        "created_at": created_user["CreatedAt"],
    }


def authenticate_user(email: str, password: str, connection) -> dict:
    """Authenticate a user using Azure SQL Server."""

    repository = UserRepository(connection)

    normalized_email = email.strip().lower()

    user = repository.get_by_email(normalized_email)

    if not user:
        raise InvalidCredentialsError("Invalid email or password.")

    if not verify_password(password, user["PasswordHash"]):
        raise InvalidCredentialsError("Invalid email or password.")

    if not user["IsActive"]:
        raise InactiveUserError("This account is inactive.")

    # Update the user's last login timestamp.
    repository.update_last_login(int(user["UserID"]))

    # Generate JWT using the SQL Server UserID.
    is_superadmin = bool(user["IsSuperAdmin"])

    access_token = create_access_token(
        subject=str(user["UserID"]),
        additional_claims={
            "role": "superadmin" if is_superadmin else "viewer",
            "is_superadmin": is_superadmin,
        },
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }
