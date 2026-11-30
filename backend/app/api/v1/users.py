"""User profile and RBAC endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_user,
    get_db,
    require_administrator,
    require_analyst,
    verify_csrf_protection,
)
from app.models.user import User
from app.schemas.auth import UpdateProfileRequest, UserResponse
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/users", tags=["Users"])


@router.patch("/me", response_model=UserResponse)
async def update_my_profile(
    payload: UpdateProfileRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf_protection),
):
    """Updates non-sensitive profile information for the current user."""
    old_name = current_user.display_name
    current_user.display_name = payload.display_name.strip()
    await db.flush()

    await record_audit_event(
        db=db,
        actor_id=current_user.id,
        event_type="user.profile_updated",
        target_id=str(current_user.id),
        outcome="success",
        details=f"Display name updated from '{old_name}' to '{current_user.display_name}'",
    )
    return UserResponse.model_validate(current_user)


@router.get("/analyst/dashboard-data")
async def get_analyst_dashboard(
    current_user: User = Depends(require_analyst),
):
    """Protected endpoint accessible only to Analysts and Administrators."""
    return {
        "status": "authorized",
        "message": "Welcome to Analyst Command Workspace",
        "analyst_id": str(current_user.id),
        "role": current_user.role,
    }


@router.get("/admin/system-controls")
async def get_admin_system_controls(
    current_user: User = Depends(require_administrator),
):
    """Protected endpoint accessible strictly to Administrators."""
    return {
        "status": "authorized",
        "message": "Administrator System Controls Accessible",
        "admin_id": str(current_user.id),
        "role": current_user.role,
    }
