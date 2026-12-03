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


class EntityType(StrEnum):
    """Canonical entity classifications for ThreatGraph."""

    INCIDENT = "incident"
    URL = "url"
    DOMAIN = "domain"
    IPV4 = "ipv4"
    IPV6 = "ipv6"
    EMAIL = "email"
    PHONE = "phone"
    SOCIAL_HANDLE = "social_handle"
    MESSAGING_ACCOUNT = "messaging_account"
    ORGANIZATION_BRAND = "organization_brand"
    UPI_ID = "upi_id"
    CRYPTO_ADDRESS = "crypto_address"


class EntityStatus(StrEnum):
    """Operational status of a graph entity."""

    ACTIVE = "active"
    MERGED = "merged"
    DISMISSED = "dismissed"
    FLAGGED = "flagged"


class EntityVerificationStatus(StrEnum):
    """Analyst verification state of a graph entity."""

    UNVERIFIED = "unverified"
    ANALYST_VERIFIED = "analyst_verified"
    AUTOMATED_EXTRACTION = "automated_extraction"
    FALSE_POSITIVE = "false_positive"


class ObservationSourceType(StrEnum):
    """Origin vector for an observed indicator entity."""

    INCIDENT_REPORT = "incident_report"
    SCANNER_RESULT = "scanner_result"
    EVIDENCE_METADATA = "evidence_metadata"
    ANALYST_ASSERTION = "analyst_assertion"
    EXTERNAL_INTELLIGENCE = "external_intelligence"


class GraphRelationshipType(StrEnum):
    """Semantics of directed relationships between entities in ThreatGraph."""

    OBSERVED_IN_REPORT = "observed_in_report"
    OBSERVED_IN_SCAN = "observed_in_scan"
    SUPPORTED_BY_EVIDENCE = "supported_by_evidence"
    USES_DOMAIN = "uses_domain"
    USES_IP = "uses_ip"
    CONTACTS_PHONE = "contacts_phone"
    USES_EMAIL = "uses_email"
    IMPERSONATES_BRAND = "impersonates_brand"
    SHARES_IDENTIFIER = "shares_identifier"
    CO_OCCURS_IN_REPORT = "co_occurs_in_report"
    ANALYST_LINKED = "analyst_linked"
    ANALYST_DISMISSED = "analyst_dismissed"


class RelationshipOrigin(StrEnum):
    """Provenance mechanism behind graph edge generation."""

    DETERMINISTIC_EXTRACTION = "deterministic_extraction"
    SHARED_INCIDENT = "shared_incident"
    SHARED_EVIDENCE = "shared_evidence"
    DIRECT_OBSERVATION = "direct_observation"
    ANALYST_LINKED = "analyst_linked"


class RelationshipReviewState(StrEnum):
    """Analyst review workflow status for graph edges."""

    UNREVIEWED = "unreviewed"
    CONFIRMED = "confirmed"
    DISMISSED = "dismissed"


class CampaignStatus(StrEnum):
    """Operational lifecycle status of a threat campaign cluster."""

    CANDIDATE = "candidate"
    UNDER_REVIEW = "under_review"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    MONITORING = "monitoring"
    INACTIVE = "inactive"
    ARCHIVED = "archived"


class CampaignDetectionSource(StrEnum):
    """Origin mechanism for campaign cluster formation."""

    AUTOMATED_DETECTION = "automated_detection"
    ANALYST_CREATED = "analyst_created"
    RECONCILIATION = "reconciliation"


class CampaignMembershipType(StrEnum):
    """Provenance of membership assignment to a campaign."""

    AUTOMATED_DETECTION = "automated_detection"
    MANUAL_ANALYST = "manual_analyst"


class CampaignMembershipStatus(StrEnum):
    """State of an incident or entity membership in a campaign."""

    ACTIVE = "active"
    REMOVED = "removed"


class CampaignEntityRole(StrEnum):
    """Functional role of an entity within a campaign cluster."""

    PRIMARY_IDENTIFIER = "primary_identifier"
    SUPPORTING_INFRASTRUCTURE = "supporting_infrastructure"
    TARGETED_BRAND = "targeted_brand"
    COMMUNICATION_CHANNEL = "communication_channel"


class SignalSpecificity(StrEnum):
    """Diagnostic specificity level of a threat intelligence signal."""

    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"
    GENERIC_INFRASTRUCTURE = "generic_infrastructure"


class DetectionRunStatus(StrEnum):
    """Execution status of a campaign detection or reconciliation job."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class DetectionRunMode(StrEnum):
    """Execution mode of a campaign detection job."""

    FULL_RECONCILE = "full_reconcile"
    INCREMENTAL = "incremental"
    MANUAL_TRIGGER = "manual_trigger"


class RiskSubjectType(StrEnum):
    """Target subject type evaluated by the Phase 8 Risk Engine."""

    INCIDENT = "incident"
    ENTITY = "entity"
    CAMPAIGN = "campaign"


class RiskUrgencyLevel(StrEnum):
    """Time-sensitivity urgency tier distinct from composite risk severity."""

    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class RiskOverrideAction(StrEnum):
    """Analyst governance actions on a persisted risk assessment."""

    OVERRIDE = "override"
    RESTORE = "restore"
    DISPUTE = "dispute"


class SignalContributionDirection(StrEnum):
    """Direction of a signal's influence on the risk assessment."""

    INCREASES_RISK = "increases_risk"
    MITIGATES_RISK = "mitigates_risk"
    EXCLUDED_WEAK_SIGNAL = "excluded_weak_signal"
    NEUTRAL = "neutral"


class IntelIndicatorType(StrEnum):
    """Supported indicator types for opt-in external threat intelligence."""

    URL = "url"
    DOMAIN = "domain"
    IPV4 = "ipv4"
    IPV6 = "ipv6"
    SHA256 = "sha256"
    SHA1 = "sha1"
    MD5 = "md5"


class IntelVerdict(StrEnum):
    """Normalized external intelligence verdict taxonomy."""

    MALICIOUS = "malicious"
    SUSPICIOUS = "suspicious"
    BENIGN_OR_NO_THREAT_FOUND = "benign_or_no_threat_found"
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"


class IntelProviderStatus(StrEnum):
    """Operational configuration status of an external intelligence provider."""

    NOT_CONFIGURED = "not_configured"
    CONFIGURED = "configured"
    DISABLED = "disabled"
    RATE_LIMITED = "rate_limited"
    TEMPORARILY_UNAVAILABLE = "temporarily_unavailable"
    INVALID_CREDENTIALS = "invalid_credentials"


class IntelReviewAction(StrEnum):
    """Analyst review actions on an external intelligence lookup."""

    ACKNOWLEDGE = "acknowledge"
    RELEVANT = "relevant"
    IRRELEVANT = "irrelevant"
    DISPUTE = "dispute"
    DISMISS = "dismiss"
    REOPEN = "reopen"


class IntelPrivacyMode(StrEnum):
    """Privacy-preserving lookup modes for external intelligence."""

    DISABLED = "disabled"
    MANUAL_LOOKUP = "manual_lookup"
    SELECTIVE_PROVIDER = "selective_provider"


class ResponseCaseStatus(StrEnum):
    """Governed lifecycle states for Phase 10 Response Cases."""

    OPEN = "open"
    ASSESSING = "assessing"
    PLANNING = "planning"
    AWAITING_APPROVAL = "awaiting_approval"
    IN_PROGRESS = "in_progress"
    MONITORING = "monitoring"
    CONTAINED = "contained"
    RESOLVED = "resolved"
    CLOSED = "closed"
    REOPENED = "reopened"


class ResponsePriority(StrEnum):
    """Operational response priority levels."""

    INFORMATIONAL = "informational"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class ResponseTaskStatus(StrEnum):
    """Execution states for human-assigned response tasks."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ResponseApprovalStatus(StrEnum):
    """Authorization states for consequential response actions."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class ManualActionVerificationStatus(StrEnum):
    """Verification states for externally executed manual actions."""

    NOT_VERIFIED = "not_verified"
    PENDING_VERIFICATION = "pending_verification"
    VERIFIED = "verified"
    FAILED = "failed"
    INCONCLUSIVE = "inconclusive"


class PlaybookStatus(StrEnum):
    """Publication lifecycle for response playbooks."""

    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class GuidanceHandoffStatus(StrEnum):
    """Tracking states for victim protection guidance preparation and handoff."""

    PREPARED = "prepared"
    HANDED_OFF = "handed_off"
    ACKNOWLEDGED = "acknowledged"
    NOT_APPLICABLE = "not_applicable"







