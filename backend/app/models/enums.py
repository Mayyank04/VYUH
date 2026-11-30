"""Centralized Role and Status Enums for VYUH Platform."""

from enum import StrEnum


class UserRole(StrEnum):
    """Hierarchical user roles within the platform."""

    CITIZEN = "citizen"
    ANALYST = "analyst"
    ADMINISTRATOR = "administrator"


class AccountStatus(StrEnum):
    """Lifecycle statuses for user accounts."""

    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


class OrganizationRole(StrEnum):
    """Membership roles within an organization."""

    OWNER = "owner"
    ADMIN = "admin"
    ANALYST = "analyst"
    MEMBER = "member"


class OrganizationStatus(StrEnum):
    """Lifecycle statuses for organizations."""

    ACTIVE = "active"
    SUSPENDED = "suspended"
    PENDING_VERIFICATION = "pending_verification"
