# VYUH — Authorization & Role-Based Access Control (RBAC)

**Status:** Phase 2 Operational  
**Paradigm:** Centralized Backend Policy Enforcement & Deny-by-Default  

---

## 1. Role Definitions & Permissions Matrix

VYUH defines three distinct user roles governed centrally via `app.models.enums.UserRole`:

| Feature / Workspace | Citizen | Analyst | Administrator |
| :--- | :---: | :---: | :---: |
| **Personal Account & Profile** | ✓ Allowed | ✓ Allowed | ✓ Allowed |
| **Manage Own Active Sessions** | ✓ Allowed | ✓ Allowed | ✓ Allowed |
| **Citizen Dashboard Shell** | ✓ Allowed | ✓ Allowed | ✓ Allowed |
| **View Privacy & Data Policies** | ✓ Allowed | ✓ Allowed | ✓ Allowed |
| **Incident Reporting (Phase 4)** | ✓ Allowed | ✓ Allowed | ✓ Allowed |
| **Analyst Workspaces (Scanner/Graph)** | ✕ Denied | ✓ Allowed | ✓ Allowed |
| **Analyst Triage Queue (Phase 6)** | ✕ Denied | ✓ Allowed | ✓ Allowed |
| **Audit Log Inspection (Phase 11)** | ✕ Denied | ✕ Denied | ✓ Allowed |
| **User Role Promotion / Suspension** | ✕ Denied | ✕ Denied | ✓ Allowed |
| **System-wide Infrastructure Controls** | ✕ Denied | ✕ Denied | ✓ Allowed |

---

## 2. Immutable Citizen Registration & Anti-Escalation

1. **No Client-Selectable Roles:** Public self-registration (`POST /api/v1/auth/register`) accepts only `display_name`, `email`, and `password`. The Pydantic schema excludes `role` from the request payload entirely.
2. **Deterministic Role Assignment:** The registration service unconditionally binds `new_user.role = UserRole.CITIZEN.value`.
3. **Privilege Elevation:** Promotion to `analyst` or `administrator` can only occur through authorized administrative endpoints or controlled database initialization.

---

## 3. Backend Dependency Implementation

All endpoints enforce authorization using FastAPI's dependency injection system:

```python
from app.api.deps import require_analyst, require_administrator

@router.get("/analyst/dashboard-data")
async def get_analyst_data(current_user: User = Depends(require_analyst)):
    # Accessible only to Analyst and Administrator roles
    return {"status": "authorized"}

@router.get("/admin/system-controls")
async def get_admin_data(current_user: User = Depends(require_administrator)):
    # Accessible strictly to Administrator role
    return {"status": "authorized"}
```

If an authenticated user with insufficient permissions invokes a protected endpoint, the backend immediately halts execution and emits `HTTP 403 Forbidden` with detail `Access denied. Required role in: [...]`.

---

## 4. Multi-Tenant Organization Foundations

To support future law enforcement, university research labs, and enterprise security teams, the schema introduces `organizations` and `organization_memberships`.
- Unique constraint `uq_org_user_membership` prevents duplicate or conflicting memberships.
- Cross-tenant boundaries are strictly verified on the backend by querying membership records before returning organization-scoped assets.
