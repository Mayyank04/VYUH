"""Central schema exports for VYUH."""

from app.schemas.auth import (
    AuthSuccessResponse,
    LoginRequest,
    RegisterRequest,
    SessionResponse,
    UpdateProfileRequest,
    UserResponse,
)

__all__ = [
    "AuthSuccessResponse",
    "LoginRequest",
    "RegisterRequest",
    "SessionResponse",
    "UpdateProfileRequest",
    "UserResponse",
]
