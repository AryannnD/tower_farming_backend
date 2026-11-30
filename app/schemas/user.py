#app/schemas/user.py

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    """Data required to register a new user."""

    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = Field(default=None, max_length=20)


class UserResponse(BaseModel):
    """Public user information returned by the API."""

    id: str
    full_name: str
    email: EmailStr
    phone: str | None = None
    role: Literal[
        "superadmin",
        "admin",
        "farm_manager",
        "operator",
        "viewer",
    ] = "viewer"
    is_active: bool = True
    created_at: datetime

    model_config = ConfigDict(
        populate_by_name=True,
    )
