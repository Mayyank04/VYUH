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


class IncidentCategory(StrEnum):
    """Structured categories for citizen fraud and threat reports."""

    PHISHING = "phishing"
    SMS_FRAUD = "sms_fraud"
    PHONE_CALL_FRAUD = "phone_call_fraud"
    UPI_PAYMENT_FRAUD = "upi_payment_fraud"
    BANKING_FRAUD = "banking_fraud"
    CARD_FRAUD = "card_fraud"
    IDENTITY_IMPERSONATION = "identity_impersonation"
    ACCOUNT_TAKEOVER = "account_takeover"
    SOCIAL_MEDIA_FRAUD = "social_media_fraud"
    JOB_SCAM = "job_scam"
    INVESTMENT_SCAM = "investment_scam"
    ONLINE_SHOPPING_FRAUD = "online_shopping_fraud"
    DELIVERY_SCAM = "delivery_scam"
    TECH_SUPPORT_SCAM = "tech_support_scam"
    DIGITAL_ARREST = "digital_arrest"
    CRYPTO_FRAUD = "crypto_fraud"
    OTP_FRAUD = "otp_fraud"
    MALICIOUS_APP = "malicious_app"
    DATA_EXPOSURE = "data_exposure"
    OTHER = "other"


class IncidentStatus(StrEnum):
    """Governed lifecycle states for incident investigations."""

    SUBMITTED = "submitted"
    TRIAGE = "triage"
    UNDER_REVIEW = "under_review"
    NEEDS_INFORMATION = "needs_information"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"


class IncidentPriority(StrEnum):
    """Triage priority levels for incident reports."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class IncidentChannel(StrEnum):
    """Delivery vector through which fraudulent activity was initiated."""

    SMS = "sms"
    PHONE_CALL = "phone_call"
    EMAIL = "email"
    SOCIAL_MEDIA = "social_media"
    MESSAGING_APP = "messaging_app"
    WEBSITE = "website"
    ONLINE_MARKETPLACE = "online_marketplace"
    PAYMENT_APP = "payment_app"
    IN_PERSON = "in_person"
    OTHER = "other"


class ReportNoteType(StrEnum):
    """Classification of internal analyst notes."""

    INTERNAL_TRIAGE = "internal_triage"
    INVESTIGATION = "investigation"
    COLLABORATION = "collaboration"
    RESOLUTION_SUMMARY = "resolution_summary"


class EvidenceCategory(StrEnum):
    """Forensic categories for incident evidence artifacts."""

    SCREENSHOT = "screenshot"
    MESSAGE = "message"
    EMAIL = "email"
    WEBSITE_CAPTURE = "website_capture"
    PAYMENT_PROOF = "payment_proof"
    CALL_RECORD = "call_record"
    DOCUMENT = "document"
    SOCIAL_MEDIA = "social_media"
    OTHER = "other"


class EvidenceStatus(StrEnum):
    """Lifecycle preservation states for evidence records."""

    UPLOADING = "uploading"
    PRESERVED = "preserved"
    AVAILABLE = "available"
    FLAGGED = "flagged"
    INTEGRITY_MISMATCH = "integrity_mismatch"
    MISSING = "missing"
    DELETION_REQUESTED = "deletion_requested"
    RETENTION_REVIEW = "retention_review"
    DELETED = "deleted"


class IntegrityStatus(StrEnum):
    """Cryptographic integrity verification state of evidence file."""

    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    INTEGRITY_MISMATCH = "integrity_mismatch"
    MISSING = "missing"
    ERROR = "error"


class CustodyAction(StrEnum):
    """Structured chain of custody audit actions."""

    UPLOADED = "uploaded"
    ATTACHED_TO_INCIDENT = "attached_to_incident"
    METADATA_UPDATED = "metadata_updated"
    PREVIEW_REQUESTED = "preview_requested"
    DOWNLOADED = "downloaded"
    VERIFICATION_INITIATED = "verification_initiated"
    VERIFICATION_COMPLETED = "verification_completed"
    INTEGRITY_MISMATCH_DETECTED = "integrity_mismatch_detected"
    FLAGGED = "flagged"
    UNFLAGGED = "unflagged"
    ACCESS_DENIED = "access_denied"
    DELETION_REQUESTED = "deletion_requested"
    DELETION_APPROVED = "deletion_approved"
    DELETED = "deleted"
    RETENTION_EXTENDED = "retention_extended"



