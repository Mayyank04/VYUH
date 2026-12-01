"""Pure, deterministic, explainable Risk Engine for VYUH Phase 8."""

import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Any

from app.models.enums import (
    CampaignStatus,
    EntityVerificationStatus,
    IncidentStatus,
    SignalContributionDirection,
)
from app.services.risk_rules import (
    CANDIDATE_CAMPAIGN_EXPOSURE_CAP,
    CATEGORY_BASE_SEVERITY,
    DIMENSION_WEIGHTS,
    ENGINE_VERSION,
    GENERIC_ONLY_ENTITY_CAP,
    MANDATORY_LIMITATIONS_TEXT,
    REJECTED_CAMPAIGN_CAP,
    UNCORROBORATED_COMPOSITE_CAP,
    RiskRules,
    RiskSignalRecord,
)


@dataclass
class IncidentRiskInput:
    """Normalized signal snapshot for an IncidentReport."""

    report_reference: str
    category: str
    status: str
    priority: str
    ongoing: bool
    submitted_age_hours: float
    financial_loss_occurred: bool
    estimated_loss_amount: float | None
    currency: str
    funds_recovered: bool
    account_access_affected: bool
    personal_data_exposed: bool
    scanner_max_score: int | None
    scanner_verdict: str | None
    high_specificity_ioc_count: int
    moderate_specificity_ioc_count: int
    generic_infrastructure_ioc_count: int
    verified_evidence_count: int
    unverified_evidence_count: int
    compromised_evidence_count: int
    linked_non_generic_incident_count: int
    confirmed_campaign_count: int
    candidate_campaign_count: int
    rejected_campaign_count: int
    analyst_reviewed: bool


@dataclass
class EntityRiskInput:
    """Normalized signal snapshot for a ThreatGraph GraphEntity."""

    entity_reference: str
    entity_type: str
    safe_display_value: str
    verification_status: str
    is_generic_infrastructure: bool
    generic_rationale: str | None
    observation_count: int
    report_count: int
    scanner_count: int
    evidence_count: int
    verified_evidence_incident_count: int
    confirmed_campaign_count: int
    candidate_campaign_count: int
    rejected_campaign_count: int
    max_linked_scanner_score: int | None
    bounded_incident_count: int


@dataclass
class CampaignRiskInput:
    """Normalized signal snapshot for a Phase 7 Campaign."""

    campaign_reference: str
    status: str
    confidence_level: str
    unique_incident_count: int
    non_generic_pivot_count: int
    generic_excluded_count: int
    verified_evidence_incident_count: int
    total_reported_loss_inr_equiv: float
    ongoing_incident_count: int
    account_compromise_incident_count: int
    max_member_severity: int
    avg_member_severity: float


@dataclass
class RiskEvaluationResult:
    """Deterministic output produced by the Risk Engine."""

    engine_version: str
    input_fingerprint: str
    threat_severity_score: int
    exposure_score: int
    impact_score: int
    corroboration_score: int
    composite_score: int
    risk_band: str
    confidence_score: float
    confidence_level: str
    urgency_score: int
    urgency_level: str
    summary: str
    limitations_text: str
    contributing_signals: list[dict[str, Any]] = field(default_factory=list)
    mitigating_signals: list[dict[str, Any]] = field(default_factory=list)
    missing_information: list[str] = field(default_factory=list)
    calculation_trace: dict[str, Any] = field(default_factory=dict)


def compute_input_fingerprint(payload: Any) -> str:
    """Computes a stable SHA-256 fingerprint of normalized input data."""
    raw = asdict(payload) if hasattr(payload, "__dataclass_fields__") else payload
    serialized = json.dumps(raw, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _normalize_loss_points(amount: float | None, currency: str) -> tuple[int, str]:
    """Maps voluntarily reported loss to bounded [0, 35] impact points without external FX calls."""
    if not amount or amount <= 0:
        return 0, "No monetary loss amount specified"
    # Static local-first approximate normalization for triage only (INR baseline)
    inr_approx = amount if currency.upper() == "INR" else amount * 80.0
    if inr_approx >= 500_000:
        return 35, f"High reported loss (~{amount:,.0f} {currency})"
    if inr_approx >= 50_000:
        return 25, f"Significant reported loss (~{amount:,.0f} {currency})"
    if inr_approx >= 5_000:
        return 15, f"Moderate reported loss (~{amount:,.0f} {currency})"
    return 8, f"Minor reported loss (~{amount:,.0f} {currency})"


def evaluate_incident_risk(inp: IncidentRiskInput) -> RiskEvaluationResult:
    """Deterministically evaluates composite risk, confidence, and urgency for an Incident."""
    fingerprint = compute_input_fingerprint(inp)
    contributing: list[RiskSignalRecord] = []
    mitigating: list[RiskSignalRecord] = []
    missing: list[str] = []
    safeguards_applied: list[str] = []

    # ------------------------------------------------------------------
    # 1. THREAT SEVERITY (0 - 100)
    # ------------------------------------------------------------------
    base_sev = CATEGORY_BASE_SEVERITY.get(inp.category, 20)
    contributing.append(
        RiskSignalRecord(
            signal_name="incident_category_baseline",
            source_module="incident_reporting",
            source_reference=inp.report_reference,
            signal_value=inp.category,
            contribution=float(base_sev),
            direction=SignalContributionDirection.INCREASES_RISK.value,
            evidence_status="reported",
            confidence=0.65,
            explanation=f"Baseline behavioral severity for category '{inp.category}'.",
        )
    )

    scanner_pts = 0.0
    if inp.scanner_max_score is not None and inp.scanner_max_score > 0:
        scanner_pts = min(30.0, inp.scanner_max_score * 0.30)
        contributing.append(
            RiskSignalRecord(
                signal_name="static_scanner_analysis",
                source_module="threat_scanner",
                source_reference=inp.report_reference,
                signal_value=f"{inp.scanner_max_score}/100 ({inp.scanner_verdict or 'evaluated'})",
                contribution=scanner_pts,
                direction=SignalContributionDirection.INCREASES_RISK.value,
                evidence_status="observed",
                confidence=0.80,
                explanation="Static heuristic evaluation of submitted URL/message content.",
            )
        )
    else:
        missing.append("No static Threat Scanner score available for submitted artifacts.")

    ioc_pts = min(20.0, inp.high_specificity_ioc_count * 8.0 + inp.moderate_specificity_ioc_count * 3.0)
    if ioc_pts > 0:
        contributing.append(
            RiskSignalRecord(
                signal_name="high_specificity_indicators",
                source_module="indicator_extraction",
                source_reference=inp.report_reference,
                signal_value=f"{inp.high_specificity_ioc_count} high, {inp.moderate_specificity_ioc_count} moderate",
                contribution=ioc_pts,
                direction=SignalContributionDirection.INCREASES_RISK.value,
                evidence_status="extracted",
                confidence=0.75,
                explanation="Extracted non-generic technical indicators (domains, URLs, UPI, phones, IPs).",
            )
        )
    elif inp.generic_infrastructure_ioc_count == 0:
        missing.append("No actionable technical indicators extracted from report.")

    threat_severity = RiskRules.clamp_score(base_sev + scanner_pts + ioc_pts)

    # ------------------------------------------------------------------
    # 2. EXPOSURE (0 - 100)
    # ------------------------------------------------------------------
    linked_pts = min(45.0, inp.linked_non_generic_incident_count * 15.0)
    if linked_pts > 0:
        contributing.append(
            RiskSignalRecord(
                signal_name="cross_incident_graph_links",
                source_module="threatgraph",
                source_reference=inp.report_reference,
                signal_value=f"{inp.linked_non_generic_incident_count} linked incident(s)",
                contribution=linked_pts,
                direction=SignalContributionDirection.INCREASES_RISK.value,
                evidence_status="corroborated",
                confidence=0.80,
                explanation="Independent incidents connected via non-generic ThreatGraph entities.",
            )
        )

    campaign_exp_pts = 0.0
    if inp.confirmed_campaign_count > 0:
        campaign_exp_pts = min(35.0, inp.confirmed_campaign_count * 25.0)
        contributing.append(
            RiskSignalRecord(
                signal_name="confirmed_campaign_membership",
                source_module="campaign_detection",
                source_reference=inp.report_reference,
                signal_value=f"{inp.confirmed_campaign_count} confirmed campaign(s)",
                contribution=campaign_exp_pts,
                direction=SignalContributionDirection.INCREASES_RISK.value,
                evidence_status="analyst_reviewed",
                confidence=0.90,
                explanation="Incident belongs to an analyst-confirmed threat campaign cluster.",
            )
        )
    elif inp.candidate_campaign_count > 0:
        campaign_exp_pts = float(CANDIDATE_CAMPAIGN_EXPOSURE_CAP)
        contributing.append(
            RiskSignalRecord(
                signal_name="candidate_campaign_context",
                source_module="campaign_detection",
                source_reference=inp.report_reference,
                signal_value=f"{inp.candidate_campaign_count} unconfirmed candidate(s)",
                contribution=campaign_exp_pts,
                direction=SignalContributionDirection.INCREASES_RISK.value,
                evidence_status="observed",
                confidence=0.45,
                explanation="Unconfirmed candidate campaign association (capped at +5 exposure).",
            )
        )

    if inp.rejected_campaign_count > 0:
        mitigating.append(
            RiskSignalRecord(
                signal_name="rejected_campaign_excluded",
                source_module="campaign_detection",
                source_reference=inp.report_reference,
                signal_value=f"{inp.rejected_campaign_count} rejected",
                contribution=0.0,
                direction=SignalContributionDirection.EXCLUDED_WEAK_SIGNAL.value,
                evidence_status="analyst_reviewed",
                confidence=0.95,
                explanation="Analyst-rejected campaign associations are excluded from risk inflation.",
            )
        )

    if inp.generic_infrastructure_ioc_count > 0:
        mitigating.append(
            RiskSignalRecord(
                signal_name="generic_infrastructure_excluded",
                source_module="campaign_rules",
                source_reference=inp.report_reference,
                signal_value=f"{inp.generic_infrastructure_ioc_count} generic IOC(s)",
                contribution=0.0,
                direction=SignalContributionDirection.EXCLUDED_WEAK_SIGNAL.value,
                evidence_status="observed",
                confidence=0.95,
                explanation="Generic shared infrastructure (public mail, URL shorteners, public DNS/CDN) excluded from exposure.",
            )
        )

    exposure = RiskRules.clamp_score(linked_pts + campaign_exp_pts + min(20.0, inp.high_specificity_ioc_count * 5.0))

    # ------------------------------------------------------------------
    # 3. IMPACT (0 - 100): Reported vs Verified
    # ------------------------------------------------------------------
    raw_impact = 0.0
    if inp.financial_loss_occurred:
        loss_pts, loss_desc = _normalize_loss_points(inp.estimated_loss_amount, inp.currency)
        loss_pts = max(loss_pts, 15)
        raw_impact += loss_pts
        contributing.append(
            RiskSignalRecord(
                signal_name="reported_financial_loss",
                source_module="incident_reporting",
                source_reference=inp.report_reference,
                signal_value=loss_desc,
                contribution=float(loss_pts),
                direction=SignalContributionDirection.INCREASES_RISK.value,
                evidence_status="verified" if inp.verified_evidence_count > 0 else "reported",
                confidence=0.85 if inp.verified_evidence_count > 0 else 0.45,
                explanation="Voluntarily reported financial impact.",
            )
        )
        if inp.estimated_loss_amount is None:
            missing.append("Financial loss occurred but exact estimated amount was not provided.")
    else:
        missing.append("No confirmed financial loss reported.")

    if inp.account_access_affected:
        raw_impact += 25.0
        contributing.append(
            RiskSignalRecord(
                signal_name="account_compromise_reported",
                source_module="incident_reporting",
                source_reference=inp.report_reference,
                signal_value="account_access_affected=True",
                contribution=25.0,
                direction=SignalContributionDirection.INCREASES_RISK.value,
                evidence_status="reported",
                confidence=0.55,
                explanation="Reporter indicated unauthorized account access or takeover.",
            )
        )

    if inp.personal_data_exposed:
        raw_impact += 20.0
        contributing.append(
            RiskSignalRecord(
                signal_name="personal_data_exposure_reported",
                source_module="incident_reporting",
                source_reference=inp.report_reference,
                signal_value="personal_data_exposed=True",
                contribution=20.0,
                direction=SignalContributionDirection.INCREASES_RISK.value,
                evidence_status="reported",
                confidence=0.55,
                explanation="Reporter indicated sensitive personal data exposure.",
            )
        )

    if inp.funds_recovered:
        raw_impact = max(0.0, raw_impact - 15.0)
        mitigating.append(
            RiskSignalRecord(
                signal_name="funds_recovered",
                source_module="incident_reporting",
                source_reference=inp.report_reference,
                signal_value="funds_recovered=True",
                contribution=-15.0,
                direction=SignalContributionDirection.MITIGATES_RISK.value,
                evidence_status="reported",
                confidence=0.60,
                explanation="Reported funds recovery reduces residual financial impact.",
            )
        )

    # Distinguish Reported Impact from Verified Impact: cap unverified impact at 55
    if inp.verified_evidence_count == 0 and not inp.analyst_reviewed and raw_impact > 55.0:
        safeguards_applied.append("unverified_impact_cap_55")
        raw_impact = 55.0

    impact = RiskRules.clamp_score(raw_impact)

    # ------------------------------------------------------------------
    # 4. CORROBORATION (0 - 100)
    # ------------------------------------------------------------------
    corr_pts = 0.0
    if inp.verified_evidence_count > 0:
        ev_pts = min(50.0, inp.verified_evidence_count * 25.0)
        corr_pts += ev_pts
        contributing.append(
            RiskSignalRecord(
                signal_name="verified_forensic_evidence",
                source_module="evidence_vault",
                source_reference=inp.report_reference,
                signal_value=f"{inp.verified_evidence_count} verified artifact(s)",
                contribution=ev_pts,
                direction=SignalContributionDirection.INCREASES_RISK.value,
                evidence_status="verified",
                confidence=0.95,
                explanation="SHA-256 verified evidence artifacts corroborate this incident.",
            )
        )
    else:
        missing.append("No SHA-256 verified evidence attached.")

    if inp.unverified_evidence_count > 0:
        corr_pts += min(15.0, inp.unverified_evidence_count * 8.0)

    if inp.compromised_evidence_count > 0:
        mitigating.append(
            RiskSignalRecord(
                signal_name="compromised_evidence_integrity",
                source_module="evidence_vault",
                source_reference=inp.report_reference,
                signal_value=f"{inp.compromised_evidence_count} compromised artifact(s)",
                contribution=-15.0,
                direction=SignalContributionDirection.MITIGATES_RISK.value,
                evidence_status="compromised",
                confidence=0.95,
                explanation="Evidence integrity mismatch lowers assessment reliability.",
            )
        )

    if inp.analyst_reviewed:
        corr_pts += 20.0
    else:
        missing.append("Pending formal analyst triage/review.")

    if inp.scanner_max_score is not None and inp.scanner_max_score >= 40:
        corr_pts += 20.0

    corroboration = RiskRules.clamp_score(corr_pts)

    # ------------------------------------------------------------------
    # 5. COMPOSITE SCORE & WEAK-EVIDENCE SAFEGUARD
    # ------------------------------------------------------------------
    raw_composite = (
        DIMENSION_WEIGHTS["threat_severity"] * threat_severity
        + DIMENSION_WEIGHTS["impact"] * impact
        + DIMENSION_WEIGHTS["exposure"] * exposure
        + DIMENSION_WEIGHTS["corroboration"] * corroboration
    )

    has_strong_corroboration = (
        inp.verified_evidence_count > 0
        or (inp.scanner_max_score is not None and inp.scanner_max_score >= 40)
        or inp.high_specificity_ioc_count > 0
        or inp.confirmed_campaign_count > 0
    )
    if not has_strong_corroboration and raw_composite > UNCORROBORATED_COMPOSITE_CAP:
        safeguards_applied.append("uncorroborated_composite_cap_59")
        raw_composite = float(UNCORROBORATED_COMPOSITE_CAP)

    composite_score = RiskRules.clamp_score(raw_composite)
    risk_band = RiskRules.determine_risk_band(composite_score).value

    # ------------------------------------------------------------------
    # 6. CONFIDENCE (0.0 - 1.0) — Distinct from Severity
    # ------------------------------------------------------------------
    conf = 0.20  # Baseline citizen intake
    if inp.verified_evidence_count > 0:
        conf += min(0.35, inp.verified_evidence_count * 0.20)
    elif inp.unverified_evidence_count > 0:
        conf += 0.10
    if inp.high_specificity_ioc_count > 0:
        conf += 0.15
    if inp.scanner_max_score is not None:
        conf += 0.15
    if inp.analyst_reviewed:
        conf += 0.15
    if inp.linked_non_generic_incident_count > 0:
        conf += 0.10
    if inp.compromised_evidence_count > 0:
        conf -= 0.25
    confidence_score = round(max(0.05, min(0.98, conf)), 2)
    confidence_level = RiskRules.determine_confidence_level(confidence_score).value

    # ------------------------------------------------------------------
    # 7. URGENCY (0 - 100) — Distinct from Risk Score
    # ------------------------------------------------------------------
    urg = 15.0
    if inp.ongoing:
        urg += 35.0
    if inp.submitted_age_hours <= 24:
        urg += 20.0
    elif inp.submitted_age_hours <= 72:
        urg += 10.0
    if inp.account_access_affected:
        urg += 15.0
    if inp.financial_loss_occurred and not inp.funds_recovered:
        urg += 15.0
    if inp.status == IncidentStatus.ESCALATED.value:
        urg += 15.0
    elif inp.status in (IncidentStatus.RESOLVED.value, IncidentStatus.CLOSED.value):
        urg = min(urg, 20.0)
        mitigating.append(
            RiskSignalRecord(
                signal_name="incident_resolved_or_closed",
                source_module="incident_reporting",
                source_reference=inp.report_reference,
                signal_value=inp.status,
                contribution=-30.0,
                direction=SignalContributionDirection.MITIGATES_RISK.value,
                evidence_status="analyst_reviewed",
                confidence=0.90,
                explanation="Incident is resolved/closed, reducing operational triage urgency.",
            )
        )

    urgency_score = RiskRules.clamp_score(urg)
    urgency_level = RiskRules.determine_urgency_level(urgency_score).value

    summary = (
        f"Incident {inp.report_reference} assessed at {composite_score}/100 ({risk_band.upper()}) "
        f"with {confidence_level} confidence ({confidence_score:.2f}) and {urgency_level} triage urgency. "
        f"Severity={threat_severity}, Impact={impact}, Exposure={exposure}, Corroboration={corroboration}."
    )

    trace = {
        "engine_version": ENGINE_VERSION,
        "subject_type": "incident",
        "formula": "0.40*severity + 0.25*impact + 0.20*exposure + 0.15*corroboration",
        "weights": DIMENSION_WEIGHTS,
        "dimensions": {
            "threat_severity": threat_severity,
            "impact": impact,
            "exposure": exposure,
            "corroboration": corroboration,
        },
        "raw_composite": round(raw_composite, 2),
        "clamped_composite": composite_score,
        "risk_band": risk_band,
        "safeguards_applied": safeguards_applied,
        "confidence_score": confidence_score,
        "urgency_score": urgency_score,
    }

    return RiskEvaluationResult(
        engine_version=ENGINE_VERSION,
        input_fingerprint=fingerprint,
        threat_severity_score=threat_severity,
        exposure_score=exposure,
        impact_score=impact,
        corroboration_score=corroboration,
        composite_score=composite_score,
        risk_band=risk_band,
        confidence_score=confidence_score,
        confidence_level=confidence_level,
        urgency_score=urgency_score,
        urgency_level=urgency_level,
        summary=summary,
        limitations_text=MANDATORY_LIMITATIONS_TEXT,
        contributing_signals=[s.to_dict() for s in contributing],
        mitigating_signals=[s.to_dict() for s in mitigating],
        missing_information=missing,
        calculation_trace=trace,
    )


def evaluate_entity_risk(inp: EntityRiskInput) -> RiskEvaluationResult:
    """Deterministically evaluates bounded risk for a ThreatGraph GraphEntity."""
    fingerprint = compute_input_fingerprint(inp)
    contributing: list[RiskSignalRecord] = []
    mitigating: list[RiskSignalRecord] = []
    missing: list[str] = []
    safeguards_applied: list[str] = []

    if inp.is_generic_infrastructure:
        safeguards_applied.append("generic_infrastructure_entity_cap_19")
        mitigating.append(
            RiskSignalRecord(
                signal_name="generic_infrastructure_disqualification",
                source_module="campaign_rules",
                source_reference=inp.entity_reference,
                signal_value=inp.safe_display_value,
                contribution=0.0,
                direction=SignalContributionDirection.EXCLUDED_WEAK_SIGNAL.value,
                evidence_status="observed",
                confidence=0.95,
                explanation=inp.generic_rationale or "Shared public infrastructure cannot be scored as malicious.",
            )
        )
        return RiskEvaluationResult(
            engine_version=ENGINE_VERSION,
            input_fingerprint=fingerprint,
            threat_severity_score=5,
            exposure_score=min(15, inp.report_count * 2),
            impact_score=0,
            corroboration_score=0,
            composite_score=min(GENERIC_ONLY_ENTITY_CAP, 10),
            risk_band=RiskRules.determine_risk_band(10).value,
            confidence_score=0.90,
            confidence_level=RiskRules.determine_confidence_level(0.90).value,
            urgency_score=5,
            urgency_level=RiskRules.determine_urgency_level(5).value,
            summary=(
                f"Entity {inp.entity_reference} ({inp.safe_display_value}) is classified as generic shared "
                f"infrastructure and capped at Informational risk."
            ),
            limitations_text=MANDATORY_LIMITATIONS_TEXT,
            contributing_signals=[],
            mitigating_signals=[s.to_dict() for s in mitigating],
            missing_information=["Generic infrastructure requires specific pivot indicators for attribution."],
            calculation_trace={
                "engine_version": ENGINE_VERSION,
                "subject_type": "entity",
                "safeguards_applied": safeguards_applied,
                "clamped_composite": 10,
            },
        )

    # Non-generic entity evaluation (bounded, no recursive neighbor propagation)
    sev = 20.0
    if inp.verification_status == EntityVerificationStatus.ANALYST_VERIFIED.value:
        sev += 45.0
        contributing.append(
            RiskSignalRecord(
                signal_name="analyst_verified_entity",
                source_module="threatgraph",
                source_reference=inp.entity_reference,
                signal_value=inp.verification_status,
                contribution=45.0,
                direction=SignalContributionDirection.INCREASES_RISK.value,
                evidence_status="analyst_reviewed",
                confidence=0.95,
                explanation="Entity explicitly verified by an analyst.",
            )
        )
    elif inp.verification_status == EntityVerificationStatus.AUTOMATED_EXTRACTION.value:
        sev += 15.0
    elif inp.verification_status == EntityVerificationStatus.FALSE_POSITIVE.value:
        sev = 0.0
        safeguards_applied.append("analyst_marked_false_positive")
        mitigating.append(
            RiskSignalRecord(
                signal_name="analyst_marked_false_positive",
                source_module="threatgraph",
                source_reference=inp.entity_reference,
                signal_value="false_positive",
                contribution=-50.0,
                direction=SignalContributionDirection.MITIGATES_RISK.value,
                evidence_status="analyst_reviewed",
                confidence=0.95,
                explanation="Analyst marked entity as false positive.",
            )
        )

    if inp.max_linked_scanner_score and inp.max_linked_scanner_score > 0:
        sev += min(25.0, inp.max_linked_scanner_score * 0.25)

    exposure = RiskRules.clamp_score(
        min(50.0, inp.report_count * 12.0)
        + min(25.0, inp.observation_count * 4.0)
        + (25.0 if inp.confirmed_campaign_count > 0 else 0.0)
    )
    corroboration = RiskRules.clamp_score(
        min(45.0, inp.verified_evidence_incident_count * 20.0)
        + min(25.0, inp.scanner_count * 10.0)
        + (25.0 if inp.confirmed_campaign_count > 0 else 0.0)
    )
    impact = RiskRules.clamp_score(min(60.0, inp.report_count * 15.0))
    threat_severity = RiskRules.clamp_score(sev)

    raw_composite = (
        0.45 * threat_severity
        + 0.25 * exposure
        + 0.20 * corroboration
        + 0.10 * impact
    )
    if inp.verification_status == EntityVerificationStatus.FALSE_POSITIVE.value:
        raw_composite = min(raw_composite, 10.0)
    elif inp.report_count <= 1 and inp.verified_evidence_incident_count == 0 and inp.confirmed_campaign_count == 0:
        safeguards_applied.append("single_unverified_entity_cap_59")
        raw_composite = min(raw_composite, float(UNCORROBORATED_COMPOSITE_CAP))

    composite_score = RiskRules.clamp_score(raw_composite)
    risk_band = RiskRules.determine_risk_band(composite_score).value

    conf = 0.25 + min(0.30, inp.observation_count * 0.05) + min(0.25, inp.verified_evidence_incident_count * 0.15)
    if inp.verification_status != EntityVerificationStatus.UNVERIFIED.value:
        conf += 0.20
    confidence_score = round(min(0.95, conf), 2)
    confidence_level = RiskRules.determine_confidence_level(confidence_score).value

    urgency_score = RiskRules.clamp_score(min(100, inp.report_count * 15 + (25 if inp.confirmed_campaign_count > 0 else 0)))
    urgency_level = RiskRules.determine_urgency_level(urgency_score).value

    if inp.verified_evidence_incident_count == 0:
        missing.append("No verified evidence artifacts linked to this entity's incidents.")

    return RiskEvaluationResult(
        engine_version=ENGINE_VERSION,
        input_fingerprint=fingerprint,
        threat_severity_score=threat_severity,
        exposure_score=exposure,
        impact_score=impact,
        corroboration_score=corroboration,
        composite_score=composite_score,
        risk_band=risk_band,
        confidence_score=confidence_score,
        confidence_level=confidence_level,
        urgency_score=urgency_score,
        urgency_level=urgency_level,
        summary=(
            f"Entity {inp.entity_reference} ({inp.safe_display_value}) scored {composite_score}/100 "
            f"({risk_band.upper()}) across {inp.report_count} incident(s) and {inp.observation_count} observation(s)."
        ),
        limitations_text=MANDATORY_LIMITATIONS_TEXT,
        contributing_signals=[s.to_dict() for s in contributing],
        mitigating_signals=[s.to_dict() for s in mitigating],
        missing_information=missing,
        calculation_trace={
            "engine_version": ENGINE_VERSION,
            "subject_type": "entity",
            "dimensions": {
                "threat_severity": threat_severity,
                "exposure": exposure,
                "corroboration": corroboration,
                "impact": impact,
            },
            "safeguards_applied": safeguards_applied,
            "clamped_composite": composite_score,
        },
    )


def evaluate_campaign_risk(inp: CampaignRiskInput) -> RiskEvaluationResult:
    """Deterministically evaluates bounded risk for a Phase 7 Campaign."""
    fingerprint = compute_input_fingerprint(inp)
    contributing: list[RiskSignalRecord] = []
    mitigating: list[RiskSignalRecord] = []
    missing: list[str] = []
    safeguards_applied: list[str] = []

    if inp.status == CampaignStatus.REJECTED.value:
        safeguards_applied.append("rejected_campaign_cap_19")
        mitigating.append(
            RiskSignalRecord(
                signal_name="analyst_rejected_campaign",
                source_module="campaign_detection",
                source_reference=inp.campaign_reference,
                signal_value="rejected",
                contribution=0.0,
                direction=SignalContributionDirection.MITIGATES_RISK.value,
                evidence_status="analyst_reviewed",
                confidence=0.95,
                explanation="Campaign candidate was rejected by an analyst.",
            )
        )
        return RiskEvaluationResult(
            engine_version=ENGINE_VERSION,
            input_fingerprint=fingerprint,
            threat_severity_score=0,
            exposure_score=0,
            impact_score=0,
            corroboration_score=0,
            composite_score=min(REJECTED_CAMPAIGN_CAP, 10),
            risk_band=RiskRules.determine_risk_band(10).value,
            confidence_score=0.95,
            confidence_level=RiskRules.determine_confidence_level(0.95).value,
            urgency_score=0,
            urgency_level=RiskRules.determine_urgency_level(0).value,
            summary=f"Campaign {inp.campaign_reference} was rejected by analyst review and is capped at Informational.",
            limitations_text=MANDATORY_LIMITATIONS_TEXT,
            contributing_signals=[],
            mitigating_signals=[s.to_dict() for s in mitigating],
            missing_information=[],
            calculation_trace={
                "engine_version": ENGINE_VERSION,
                "subject_type": "campaign",
                "safeguards_applied": safeguards_applied,
                "clamped_composite": 10,
            },
        )

    # Unique incident count & non-generic pivots (never sum member scores!)
    threat_severity = RiskRules.clamp_score(
        0.65 * inp.max_member_severity + 0.35 * inp.avg_member_severity
    )
    exposure = RiskRules.clamp_score(
        min(60.0, inp.unique_incident_count * 12.0) + min(40.0, inp.non_generic_pivot_count * 15.0)
    )
    loss_pts, _ = _normalize_loss_points(inp.total_reported_loss_inr_equiv, "INR")
    impact = RiskRules.clamp_score(
        loss_pts + min(40.0, inp.account_compromise_incident_count * 20.0)
    )
    corroboration = RiskRules.clamp_score(
        min(50.0, inp.verified_evidence_incident_count * 20.0)
        + (35.0 if inp.status == CampaignStatus.CONFIRMED.value else 10.0)
    )

    if inp.generic_excluded_count > 0:
        mitigating.append(
            RiskSignalRecord(
                signal_name="generic_pivots_excluded",
                source_module="campaign_rules",
                source_reference=inp.campaign_reference,
                signal_value=f"{inp.generic_excluded_count} generic entity(ies)",
                contribution=0.0,
                direction=SignalContributionDirection.EXCLUDED_WEAK_SIGNAL.value,
                evidence_status="observed",
                confidence=0.95,
                explanation="Generic infrastructure entities were excluded from campaign risk.",
            )
        )

    raw_composite = (
        DIMENSION_WEIGHTS["threat_severity"] * threat_severity
        + DIMENSION_WEIGHTS["impact"] * impact
        + DIMENSION_WEIGHTS["exposure"] * exposure
        + DIMENSION_WEIGHTS["corroboration"] * corroboration
    )

    if inp.status == CampaignStatus.CANDIDATE.value and raw_composite > 69.0:
        safeguards_applied.append("unconfirmed_candidate_campaign_cap_69")
        raw_composite = 69.0

    composite_score = RiskRules.clamp_score(raw_composite)
    risk_band = RiskRules.determine_risk_band(composite_score).value

    conf = 0.35 + min(0.30, inp.verified_evidence_incident_count * 0.15)
    if inp.status == CampaignStatus.CONFIRMED.value:
        conf += 0.30
    confidence_score = round(min(0.96, conf), 2)
    confidence_level = RiskRules.determine_confidence_level(confidence_score).value

    urgency_score = RiskRules.clamp_score(
        min(50, inp.ongoing_incident_count * 20)
        + min(30, inp.account_compromise_incident_count * 15)
        + (20 if inp.status == CampaignStatus.CONFIRMED.value else 10)
    )
    urgency_level = RiskRules.determine_urgency_level(urgency_score).value

    if inp.verified_evidence_incident_count == 0:
        missing.append("No member incidents have SHA-256 verified evidence.")
    if inp.status == CampaignStatus.CANDIDATE.value:
        missing.append("Campaign candidate awaits analyst confirmation.")

    return RiskEvaluationResult(
        engine_version=ENGINE_VERSION,
        input_fingerprint=fingerprint,
        threat_severity_score=threat_severity,
        exposure_score=exposure,
        impact_score=impact,
        corroboration_score=corroboration,
        composite_score=composite_score,
        risk_band=risk_band,
        confidence_score=confidence_score,
        confidence_level=confidence_level,
        urgency_score=urgency_score,
        urgency_level=urgency_level,
        summary=(
            f"Campaign {inp.campaign_reference} ({inp.status}) assessed at {composite_score}/100 "
            f"({risk_band.upper()}) across {inp.unique_incident_count} unique incident(s)."
        ),
        limitations_text=MANDATORY_LIMITATIONS_TEXT,
        contributing_signals=[s.to_dict() for s in contributing],
        mitigating_signals=[s.to_dict() for s in mitigating],
        missing_information=missing,
        calculation_trace={
            "engine_version": ENGINE_VERSION,
            "subject_type": "campaign",
            "dimensions": {
                "threat_severity": threat_severity,
                "impact": impact,
                "exposure": exposure,
                "corroboration": corroboration,
            },
            "safeguards_applied": safeguards_applied,
            "clamped_composite": composite_score,
        },
    )
