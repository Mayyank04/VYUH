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


class ScanType(StrEnum):
    """Supported threat scanner input modes."""

    URL = "url"
    MESSAGE = "message"
    COMBINED = "combined"


class RiskLevel(StrEnum):
    """Risk tiers determined by heuristic risk score."""

    INFORMATIONAL = "informational"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class ScanVerdict(StrEnum):
    """Actionable categorical determination of scan analysis."""

    NO_SIGNIFICANT_SIGNAL = "no_significant_signal"
    LOW_CONCERN = "low_concern"
    SUSPICIOUS = "suspicious"
    HIGH_RISK = "high_risk"
    CRITICAL_RISK = "critical_risk"


class ConfidenceLevel(StrEnum):
    """Confidence rating in the analysis output."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class IndicatorType(StrEnum):
    """Class of extracted observable security indicator."""

    URL = "url"
    DOMAIN = "domain"
    IPV4 = "ipv4"
    IPV6 = "ipv6"
    EMAIL = "email"
    PHONE = "phone"

