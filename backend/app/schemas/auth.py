"""Pydantic schemas for authentication and user management."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    """Payload for citizen self-registration."""

    display_name: str = Field(min_length=2, max_length=100, description="User's display or real name")
    email: EmailStr = Field(description="Valid email address")
    password: str = Field(min_length=8, max_length=128, description="Plaintext password")


class LoginRequest(BaseModel):
    """Payload for user authentication."""

    email: EmailStr = Field(description="Registered email address")
    password: str = Field(min_length=1, max_length=128, description="Plaintext password")


class UserResponse(BaseModel):
    """Public representation of an authenticated user."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    display_name: str
    role: str
    account_status: str
    created_at: datetime
    last_login_at: datetime | None = None


class SessionResponse(BaseModel):
    """Public metadata representation of an active session."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    expires_at: datetime
    last_seen_at: datetime
    ip_address: str | None = None
    user_agent: str | None = None
    is_current: bool = False


class UpdateProfileRequest(BaseModel):
    """Payload for updating user profile fields."""

    display_name: str = Field(min_length=2, max_length=100, description="Updated display name")


class AuthSuccessResponse(BaseModel):
    """Standard success response for login and registration."""

    user: UserResponse
    message: str
