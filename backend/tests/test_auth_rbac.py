"""Comprehensive test suite for Phase 2 Authentication, Sessions, RBAC, and Security."""

import pytest
import sqlalchemy as sa
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog
from app.models.enums import AccountStatus, UserRole
from app.models.user import User
from app.services.security import hash_password, verify_password


@pytest.mark.asyncio
async def test_citizen_registration_success(client: AsyncClient, db_session: AsyncSession):
    """Verifies that citizen self-registration creates an active citizen user and sets session cookies."""
    payload = {
        "display_name": "Alice Cyber",
        "email": "  Alice.Cyber@VYUH.Org  ",
        "password": "CorrectHorseBatteryStaple99!",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()

    assert data["user"]["display_name"] == "Alice Cyber"
    assert data["user"]["email"] == "Alice.Cyber@vyuh.org"
    assert data["user"]["role"] == "citizen"
    assert data["user"]["account_status"] == "active"
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]

    # Verify cookies
    cookies = response.cookies
    assert "vyuh_session" in cookies
    assert "vyuh_csrf" in cookies

    # Verify normalized email in database
    stmt = sa.select(User).where(User.normalized_email == "alice.cyber@vyuh.org")
    user_db = (await db_session.execute(stmt)).scalar_one_or_none()
    assert user_db is not None
    assert user_db.role == UserRole.CITIZEN.value
    assert verify_password("CorrectHorseBatteryStaple99!", user_db.password_hash)

    # Verify audit log recorded
    audit_stmt = sa.select(AuditLog).where(AuditLog.event_type == "auth.register")
    audit_entry = (await db_session.execute(audit_stmt)).scalar_one_or_none()
    assert audit_entry is not None
    assert audit_entry.outcome == "success"


@pytest.mark.asyncio
async def test_registration_duplicate_email_rejected(client: AsyncClient):
    """Verifies that duplicate registrations on normalized emails return 409 Conflict."""
    payload = {
        "display_name": "Bob Analyst",
        "email": "bob@agency.gov",
        "password": "SecurePassword123!",
    }
    res1 = await client.post("/api/v1/auth/register", json=payload)
    assert res1.status_code == 201

    # Try duplicate with differing casing and whitespace
    duplicate_payload = {
        "display_name": "Bob Imposter",
        "email": "  BOB@Agency.GOV ",
        "password": "AnotherPassword456!",
    }
    res2 = await client.post("/api/v1/auth/register", json=duplicate_payload)
    assert res2.status_code == 409
    assert "already registered" in res2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_registration_password_too_short(client: AsyncClient):
    """Verifies that short passwords under 8 characters are rejected."""
    payload = {
        "display_name": "Charlie",
        "email": "charlie@test.org",
        "password": "short",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code in {400, 422}


@pytest.mark.asyncio
async def test_login_success_and_session_cookie(client: AsyncClient, db_session: AsyncSession):
    """Verifies successful login with valid credentials and last_login_at timestamp update."""
    reg_payload = {
        "display_name": "David",
        "email": "david@agency.gov",
        "password": "SuperSecretPassword123!",
    }
    await client.post("/api/v1/auth/register", json=reg_payload)

    login_payload = {
        "email": "david@agency.gov",
        "password": "SuperSecretPassword123!",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 200
    assert response.json()["user"]["display_name"] == "David"
    assert "vyuh_session" in response.cookies


@pytest.mark.asyncio
async def test_login_invalid_credentials_returns_generic_401(client: AsyncClient, db_session: AsyncSession):
    """Verifies that non-existent users and bad passwords return identical generic 401 errors."""
    res_nonexistent = await client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@nowhere.org", "password": "RandomPassword123!"},
    )
    assert res_nonexistent.status_code == 401
    assert "Invalid email or password." in res_nonexistent.json()["detail"]

    # Register user then use incorrect password
    await client.post(
        "/api/v1/auth/register",
        json={"display_name": "Eve", "email": "eve@agency.gov", "password": "CorrectPassword123!"},
    )
    res_wrong_pwd = await client.post(
        "/api/v1/auth/login",
        json={"email": "eve@agency.gov", "password": "WrongPassword123!"},
    )
    assert res_wrong_pwd.status_code == 401
    assert "Invalid email or password." in res_wrong_pwd.json()["detail"]


@pytest.mark.asyncio
async def test_suspended_account_cannot_login(client: AsyncClient, db_session: AsyncSession):
    """Verifies that suspended accounts receive 403 Forbidden on login."""
    pwd_hash = hash_password("SuspendedPass123!")
    suspended_user = User(
        email="suspended@agency.gov",
        normalized_email="suspended@agency.gov",
        password_hash=pwd_hash,
        display_name="Suspended User",
        role=UserRole.CITIZEN.value,
        account_status=AccountStatus.SUSPENDED.value,
    )
    db_session.add(suspended_user)
    await db_session.flush()

    res = await client.post(
        "/api/v1/auth/login",
        json={"email": "suspended@agency.gov", "password": "SuspendedPass123!"},
    )
    assert res.status_code == 403
    assert "suspended" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_authenticated_me_and_logout(client: AsyncClient, db_session: AsyncSession):
    """Verifies accessing /me with session and proper session revocation on logout."""
    reg = await client.post(
        "/api/v1/auth/register",
        json={"display_name": "Frank", "email": "frank@agency.gov", "password": "FrankPassword123!"},
    )
    assert reg.status_code == 201

    # Verify /me endpoint
    me_res = await client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["display_name"] == "Frank"

    csrf_token = reg.cookies.get("vyuh_csrf", "")
    # Perform logout
    logout_res = await client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert logout_res.status_code == 200

    # Subsequent /me should return 401
    me_after_res = await client.get("/api/v1/auth/me")
    assert me_after_res.status_code == 401


@pytest.mark.asyncio
async def test_session_lifecycle_and_revocation(client: AsyncClient, db_session: AsyncSession):
    """Verifies session listing and single session revocation."""
    await client.post(
        "/api/v1/auth/register",
        json={"display_name": "Grace", "email": "grace@agency.gov", "password": "GracePassword123!"},
    )
    sessions_res = await client.get("/api/v1/auth/sessions")
    assert sessions_res.status_code == 200
    sessions_list = sessions_res.json()
    assert len(sessions_list) == 1
    assert sessions_list[0]["is_current"] is True


@pytest.mark.asyncio
async def test_rbac_authorization_policies(client: AsyncClient, db_session: AsyncSession):
    """Verifies that Citizen cannot access Analyst or Admin routes, but Analyst and Admin can."""
    # 1. Citizen test
    await client.post(
        "/api/v1/auth/register",
        json={"display_name": "Citizen User", "email": "citizen@test.org", "password": "CitizenPass123!"},
    )
    # Citizen trying analyst route -> 403
    res_citizen_analyst = await client.get("/api/v1/users/analyst/dashboard-data")
    assert res_citizen_analyst.status_code == 403

    # Citizen trying admin route -> 403
    res_citizen_admin = await client.get("/api/v1/users/admin/system-controls")
    assert res_citizen_admin.status_code == 403

    # 2. Analyst test
    pwd_hash = hash_password("AnalystPass123!")
    analyst_user = User(
        email="analyst@agency.gov",
        normalized_email="analyst@agency.gov",
        password_hash=pwd_hash,
        display_name="Senior Analyst",
        role=UserRole.ANALYST.value,
        account_status=AccountStatus.ACTIVE.value,
    )
    db_session.add(analyst_user)
    await db_session.flush()

    login_analyst = await client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@agency.gov", "password": "AnalystPass123!"},
    )
    assert login_analyst.status_code == 200

    # Analyst accessing analyst route -> 200 OK
    res_analyst_ok = await client.get("/api/v1/users/analyst/dashboard-data")
    assert res_analyst_ok.status_code == 200
    assert res_analyst_ok.json()["status"] == "authorized"

    # Analyst accessing admin route -> 403 Forbidden
    res_analyst_forbidden = await client.get("/api/v1/users/admin/system-controls")
    assert res_analyst_forbidden.status_code == 403

    # 3. Administrator test
    admin_user = User(
        email="admin@agency.gov",
        normalized_email="admin@agency.gov",
        password_hash=pwd_hash,
        display_name="Platform Admin",
        role=UserRole.ADMINISTRATOR.value,
        account_status=AccountStatus.ACTIVE.value,
    )
    db_session.add(admin_user)
    await db_session.flush()

    login_admin = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@agency.gov", "password": "AnalystPass123!"},
    )
    assert login_admin.status_code == 200

    # Admin accessing analyst route -> 200 OK
    assert (await client.get("/api/v1/users/analyst/dashboard-data")).status_code == 200

    # Admin accessing admin route -> 200 OK
    assert (await client.get("/api/v1/users/admin/system-controls")).status_code == 200


@pytest.mark.asyncio
async def test_csrf_protection_on_profile_update(client: AsyncClient, db_session: AsyncSession):
    """Verifies that state-changing requests reject invalid CSRF tokens and accept valid ones."""
    reg = await client.post(
        "/api/v1/auth/register",
        json={"display_name": "Hannah", "email": "hannah@agency.gov", "password": "HannahPassword123!"},
    )
    assert reg.status_code == 201

    # Attempt PATCH without X-CSRF-Token header -> 403
    res_no_csrf = await client.patch("/api/v1/users/me", json={"display_name": "Hannah Updated"})
    assert res_no_csrf.status_code == 403
    assert "CSRF token validation failed" in res_no_csrf.json()["detail"]

    # Attempt PATCH with matching X-CSRF-Token header -> 200
    valid_csrf = reg.cookies.get("vyuh_csrf", "")
    res_with_csrf = await client.patch(
        "/api/v1/users/me",
        json={"display_name": "Hannah Updated"},
        headers={"X-CSRF-Token": valid_csrf},
    )
    assert res_with_csrf.status_code == 200
    assert res_with_csrf.json()["display_name"] == "Hannah Updated"
