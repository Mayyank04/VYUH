"""Risk Assessment Persistence, Signal Gathering, Synchronization, and Override Service for VYUH Phase 8."""

import uuid
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.campaign import Campaign, CampaignEntityMembership, CampaignIncidentMembership
from app.models.enums import (
    CampaignMembershipStatus,
    CampaignStatus,
    EntityStatus,
    IncidentStatus,
    IntegrityStatus,
    RiskLevel,
    RiskOverrideAction,
    RiskSubjectType,
    SignalSpecificity,
)
from app.models.evidence import EvidenceItem
from app.models.incident import IncidentReport
from app.models.risk import RiskAssessment, RiskAssessmentHistory, RiskOverride
from app.models.scan import Scan
from app.models.threatgraph import EntityObservation, GraphEntity
from app.models.user import User
from app.services.audit_service import record_audit_event
from app.services.campaign_rules import CampaignRulesEngine
from app.services.risk_engine import (
    CampaignRiskInput,
    EntityRiskInput,
    IncidentRiskInput,
    RiskEvaluationResult,
    evaluate_campaign_risk,
    evaluate_entity_risk,
    evaluate_incident_risk,
)
from app.services.risk_rules import CATEGORY_BASE_SEVERITY, ENGINE_VERSION


def _ensure_utc(dt: datetime | None) -> datetime:
    """Normalizes naive SQLite datetimes to UTC-aware datetimes."""
    if dt is None:
        return datetime.now(UTC)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def _generate_assessment_ref() -> str:
    year = datetime.now(UTC).year
    suffix = uuid.uuid4().hex[:6].upper()
    return f"VYUH-RSK-{year}-{suffix}"


class RiskService:
    """Orchestrates deterministic risk assessment, persistence, history, and analyst overrides."""

    @staticmethod
    async def _persist_evaluation(
        db: AsyncSession,
        subject_type: str,
        subject_id: uuid.UUID,
        subject_reference: str,
        result: RiskEvaluationResult,
        trigger_reason: str,
        force_history: bool = False,
    ) -> RiskAssessment:
        """Persists or updates a RiskAssessment idempotently without duplicating identical history."""
        stmt = sa.select(RiskAssessment).where(
            RiskAssessment.subject_type == subject_type,
            RiskAssessment.subject_id == subject_id,
        )
        existing = (await db.execute(stmt)).scalar_one_or_none()
        now = datetime.now(UTC)

        if existing is None:
            assessment = RiskAssessment(
                assessment_reference=_generate_assessment_ref(),
                subject_type=subject_type,
                subject_id=subject_id,
                subject_reference=subject_reference,
                engine_version=result.engine_version,
                input_fingerprint=result.input_fingerprint,
                threat_severity_score=result.threat_severity_score,
                exposure_score=result.exposure_score,
                impact_score=result.impact_score,
                corroboration_score=result.corroboration_score,
                composite_score=result.composite_score,
                risk_band=result.risk_band,
                confidence_score=result.confidence_score,
                confidence_level=result.confidence_level,
                urgency_score=result.urgency_score,
                urgency_level=result.urgency_level,
                summary=result.summary,
                limitations_text=result.limitations_text,
                contributing_signals=result.contributing_signals,
                mitigating_signals=result.mitigating_signals,
                missing_information=result.missing_information,
                calculation_trace=result.calculation_trace,
                is_stale=False,
                stale_reason=None,
                assessed_at=now,
                updated_at=now,
            )
            db.add(assessment)
            await db.flush()

            history = RiskAssessmentHistory(
                assessment_id=assessment.id,
                subject_type=subject_type,
                subject_id=subject_id,
                engine_version=result.engine_version,
                input_fingerprint=result.input_fingerprint,
                composite_score=result.composite_score,
                risk_band=result.risk_band,
                urgency_level=result.urgency_level,
                confidence_score=result.confidence_score,
                previous_score=None,
                score_delta=result.composite_score,
                trigger_reason=trigger_reason,
                change_explanation=f"Initial risk assessment ({result.risk_band.upper()}, {result.composite_score}/100).",
                snapshot_metadata={
                    "dimensions": result.calculation_trace.get("dimensions", {}),
                    "safeguards_applied": result.calculation_trace.get("safeguards_applied", []),
                },
            )
            db.add(history)
            await db.flush()
            return assessment

        # Idempotent short-circuit: identical inputs & version and not stale
        unchanged = (
            existing.input_fingerprint == result.input_fingerprint
            and existing.engine_version == result.engine_version
            and not existing.is_stale
        )
        if unchanged and not force_history:
            return existing

        prev_score = existing.composite_score
        delta = result.composite_score - prev_score
        prev_band = existing.risk_band

        # Update engine fields while preserving analyst overrides
        existing.subject_reference = subject_reference
        existing.engine_version = result.engine_version
        existing.input_fingerprint = result.input_fingerprint
        existing.threat_severity_score = result.threat_severity_score
        existing.exposure_score = result.exposure_score
        existing.impact_score = result.impact_score
        existing.corroboration_score = result.corroboration_score
        existing.composite_score = result.composite_score
        existing.risk_band = result.risk_band
        existing.confidence_score = result.confidence_score
        existing.confidence_level = result.confidence_level
        existing.urgency_score = result.urgency_score
        existing.urgency_level = result.urgency_level
        existing.summary = result.summary
        existing.limitations_text = result.limitations_text
        existing.contributing_signals = result.contributing_signals
        existing.mitigating_signals = result.mitigating_signals
        existing.missing_information = result.missing_information
        existing.calculation_trace = result.calculation_trace
        existing.is_stale = False
        existing.stale_reason = None
        existing.assessed_at = now
        existing.updated_at = now

        if delta != 0 or prev_band != result.risk_band or force_history:
            direction_word = "increased" if delta > 0 else ("decreased" if delta < 0 else "re-evaluated")
            change_exp = (
                f"Risk {direction_word} from {prev_score} ({prev_band}) to "
                f"{result.composite_score} ({result.risk_band}) via {trigger_reason}."
            )
            history = RiskAssessmentHistory(
                assessment_id=existing.id,
                subject_type=subject_type,
                subject_id=subject_id,
                engine_version=result.engine_version,
                input_fingerprint=result.input_fingerprint,
                composite_score=result.composite_score,
                risk_band=result.risk_band,
                urgency_level=result.urgency_level,
                confidence_score=result.confidence_score,
                previous_score=prev_score,
                score_delta=delta,
                trigger_reason=trigger_reason,
                change_explanation=change_exp,
                snapshot_metadata={
                    "dimensions": result.calculation_trace.get("dimensions", {}),
                    "safeguards_applied": result.calculation_trace.get("safeguards_applied", []),
                },
            )
            db.add(history)

        await db.flush()
        return existing

    @classmethod
    async def assess_incident(
        cls,
        db: AsyncSession,
        incident_id: uuid.UUID,
        trigger_reason: str = "manual_reassessment",
        force: bool = False,
    ) -> RiskAssessment | None:
        """Gathers real signals for an IncidentReport and persists its RiskAssessment."""
        stmt = (
            sa.select(IncidentReport)
            .where(IncidentReport.id == incident_id, IncidentReport.deleted_at.is_(None))
            .options(
                selectinload(IncidentReport.indicators),
                selectinload(IncidentReport.evidence_items),
            )
            .execution_options(populate_existing=True)
        )
        incident = (await db.execute(stmt)).scalar_one_or_none()
        if not incident:
            return None

        # 1. Scanner signal matching target_url if present
        scanner_max_score: int | None = None
        scanner_verdict: str | None = None
        if incident.target_url:
            scan_stmt = (
                sa.select(Scan)
                .where(Scan.raw_input == incident.target_url)
                .order_by(sa.desc(Scan.risk_score))
                .limit(1)
            )
            scan = (await db.execute(scan_stmt)).scalar_one_or_none()
            if scan:
                scanner_max_score = scan.risk_score
                scanner_verdict = scan.verdict

        # 2. Evidence counts
        active_evidence = [e for e in incident.evidence_items if e.deleted_at is None]
        verified_ev = sum(1 for e in active_evidence if e.integrity_status == IntegrityStatus.VERIFIED.value)
        compromised_ev = sum(
            1
            for e in active_evidence
            if e.integrity_status
            in (
                IntegrityStatus.INTEGRITY_MISMATCH.value,
                IntegrityStatus.MISSING.value,
                IntegrityStatus.ERROR.value,
            )
        )
        unverified_ev = len(active_evidence) - verified_ev - compromised_ev

        # 3. Indicator specificity & ThreatGraph non-generic links (bounded)
        obs_stmt = (
            sa.select(EntityObservation)
            .where(EntityObservation.report_id == incident.id)
            .options(selectinload(EntityObservation.entity))
            .limit(50)
        )
        observations = (await db.execute(obs_stmt)).scalars().all()

        high_ioc = 0
        mod_ioc = 0
        gen_ioc = 0
        non_generic_entity_ids: list[uuid.UUID] = []

        if observations:
            seen_ent: set[uuid.UUID] = set()
            for obs in observations:
                ent = obs.entity
                if not ent or ent.id in seen_ent:
                    continue
                seen_ent.add(ent.id)
                spec = CampaignRulesEngine.evaluate_signal_specificity(ent)
                if spec == SignalSpecificity.GENERIC_INFRASTRUCTURE:
                    gen_ioc += 1
                elif spec == SignalSpecificity.HIGH:
                    high_ioc += 1
                    non_generic_entity_ids.append(ent.id)
                else:
                    mod_ioc += 1
                    non_generic_entity_ids.append(ent.id)
        else:
            # Fallback to extracted incident indicators before graph sync
            for ind in incident.indicators:
                if ind.indicator_type in ("url", "domain", "phone"):
                    high_ioc += 1
                else:
                    mod_ioc += 1

        # Count other incidents linked via non-generic entities (bounded)
        linked_inc_count = 0
        if non_generic_entity_ids:
            link_stmt = sa.select(sa.func.count(sa.distinct(EntityObservation.report_id))).where(
                EntityObservation.entity_id.in_(non_generic_entity_ids),
                EntityObservation.report_id.is_not(None),
                EntityObservation.report_id != incident.id,
            )
            linked_inc_count = int((await db.execute(link_stmt)).scalar() or 0)

        # 4. Campaign memberships
        camp_stmt = (
            sa.select(Campaign)
            .join(CampaignIncidentMembership, CampaignIncidentMembership.campaign_id == Campaign.id)
            .where(
                CampaignIncidentMembership.incident_id == incident.id,
                CampaignIncidentMembership.membership_status == CampaignMembershipStatus.ACTIVE.value,
            )
        )
        campaigns = (await db.execute(camp_stmt)).scalars().all()
        confirmed_camps = sum(1 for c in campaigns if c.status == CampaignStatus.CONFIRMED.value)
        rejected_camps = sum(1 for c in campaigns if c.status == CampaignStatus.REJECTED.value)
        candidate_camps = sum(
            1
            for c in campaigns
            if c.status in (CampaignStatus.CANDIDATE.value, CampaignStatus.UNDER_REVIEW.value, CampaignStatus.MONITORING.value)
        )

        # Quantize age to integer hours for stable fingerprinting across identical runs
        age_hours = round(
            max(0.0, (datetime.now(UTC) - _ensure_utc(incident.submitted_at)).total_seconds() / 3600.0),
            0,
        )
        analyst_reviewed = incident.status != IncidentStatus.SUBMITTED.value or incident.assigned_analyst_id is not None

        inp = IncidentRiskInput(
            report_reference=incident.report_reference,
            category=incident.category,
            status=incident.status,
            priority=incident.priority,
            ongoing=incident.ongoing,
            submitted_age_hours=age_hours,
            financial_loss_occurred=incident.financial_loss_occurred,
            estimated_loss_amount=float(incident.estimated_loss_amount) if incident.estimated_loss_amount is not None else None,
            currency=incident.currency,
            funds_recovered=incident.funds_recovered,
            account_access_affected=incident.account_access_affected,
            personal_data_exposed=incident.personal_data_exposed,
            scanner_max_score=scanner_max_score,
            scanner_verdict=scanner_verdict,
            high_specificity_ioc_count=high_ioc,
            moderate_specificity_ioc_count=mod_ioc,
            generic_infrastructure_ioc_count=gen_ioc,
            verified_evidence_count=verified_ev,
            unverified_evidence_count=unverified_ev,
            compromised_evidence_count=compromised_ev,
            linked_non_generic_incident_count=linked_inc_count,
            confirmed_campaign_count=confirmed_camps,
            candidate_campaign_count=candidate_camps,
            rejected_campaign_count=rejected_camps,
            analyst_reviewed=analyst_reviewed,
        )
        result = evaluate_incident_risk(inp)
        return await cls._persist_evaluation(
            db=db,
            subject_type=RiskSubjectType.INCIDENT.value,
            subject_id=incident.id,
            subject_reference=incident.report_reference,
            result=result,
            trigger_reason=trigger_reason,
            force_history=force,
        )

    @classmethod
    async def assess_entity(
        cls,
        db: AsyncSession,
        entity_id: uuid.UUID,
        trigger_reason: str = "manual_reassessment",
        force: bool = False,
    ) -> RiskAssessment | None:
        """Evaluates bounded risk for a ThreatGraph GraphEntity and updates entity.risk_score."""
        entity = (
            await db.execute(sa.select(GraphEntity).where(GraphEntity.id == entity_id))
        ).scalar_one_or_none()
        if not entity:
            return None

        is_generic, generic_rationale = CampaignRulesEngine.is_generic_infrastructure(entity)

        # Bounded incident associations (max 25)
        inc_ids_stmt = (
            sa.select(EntityObservation.report_id)
            .distinct()
            .where(
                EntityObservation.entity_id == entity.id,
                EntityObservation.report_id.is_not(None),
            )
            .limit(25)
        )
        inc_ids = [row[0] for row in (await db.execute(inc_ids_stmt)).all() if row[0] is not None]

        verified_ev_incidents = 0
        if inc_ids:
            ev_stmt = sa.select(sa.func.count(sa.distinct(EvidenceItem.incident_id))).where(
                EvidenceItem.incident_id.in_(inc_ids),
                EvidenceItem.integrity_status == IntegrityStatus.VERIFIED.value,
                EvidenceItem.deleted_at.is_(None),
            )
            verified_ev_incidents = int((await db.execute(ev_stmt)).scalar() or 0)

        # Linked scanner max score
        scan_ids_stmt = (
            sa.select(EntityObservation.scan_id)
            .distinct()
            .where(EntityObservation.entity_id == entity.id, EntityObservation.scan_id.is_not(None))
            .limit(25)
        )
        scan_ids = [row[0] for row in (await db.execute(scan_ids_stmt)).all() if row[0] is not None]
        max_scan_score: int | None = None
        if scan_ids:
            max_scan_score = (
                await db.execute(sa.select(sa.func.max(Scan.risk_score)).where(Scan.id.in_(scan_ids)))
            ).scalar()

        # Campaign memberships
        camp_stmt = (
            sa.select(Campaign)
            .join(CampaignEntityMembership, CampaignEntityMembership.campaign_id == Campaign.id)
            .where(CampaignEntityMembership.entity_id == entity.id)
        )
        camps = (await db.execute(camp_stmt)).scalars().all()
        confirmed_camps = sum(1 for c in camps if c.status == CampaignStatus.CONFIRMED.value)
        rejected_camps = sum(1 for c in camps if c.status == CampaignStatus.REJECTED.value)
        candidate_camps = sum(1 for c in camps if c.status == CampaignStatus.CANDIDATE.value)

        inp = EntityRiskInput(
            entity_reference=entity.entity_reference,
            entity_type=entity.entity_type,
            safe_display_value=entity.safe_display_value,
            verification_status=entity.verification_status,
            is_generic_infrastructure=is_generic,
            generic_rationale=generic_rationale if is_generic else None,
            observation_count=entity.observation_count,
            report_count=entity.report_count,
            scanner_count=entity.scanner_count,
            evidence_count=entity.evidence_count,
            verified_evidence_incident_count=verified_ev_incidents,
            confirmed_campaign_count=confirmed_camps,
            candidate_campaign_count=candidate_camps,
            rejected_campaign_count=rejected_camps,
            max_linked_scanner_score=int(max_scan_score) if max_scan_score is not None else None,
            bounded_incident_count=len(inc_ids),
        )
        result = evaluate_entity_risk(inp)
        entity.risk_score = result.composite_score

        return await cls._persist_evaluation(
            db=db,
            subject_type=RiskSubjectType.ENTITY.value,
            subject_id=entity.id,
            subject_reference=entity.entity_reference,
            result=result,
            trigger_reason=trigger_reason,
            force_history=force,
        )

    @classmethod
    async def assess_campaign(
        cls,
        db: AsyncSession,
        campaign_id: uuid.UUID,
        trigger_reason: str = "manual_reassessment",
        force: bool = False,
    ) -> RiskAssessment | None:
        """Evaluates bounded risk for a Phase 7 Campaign without summing member scores."""
        stmt = (
            sa.select(Campaign)
            .where(Campaign.id == campaign_id)
            .options(
                selectinload(Campaign.incident_memberships).selectinload(CampaignIncidentMembership.incident),
                selectinload(Campaign.entity_memberships).selectinload(CampaignEntityMembership.entity),
            )
        )
        campaign = (await db.execute(stmt)).scalar_one_or_none()
        if not campaign:
            return None

        active_incidents = [
            m.incident
            for m in campaign.incident_memberships
            if m.membership_status == CampaignMembershipStatus.ACTIVE.value
            and m.incident is not None
            and m.incident.deleted_at is None
        ]
        unique_inc_ids = list({inc.id for inc in active_incidents})

        non_generic_pivots = sum(
            1 for em in campaign.entity_memberships if not em.is_generic_infrastructure
        )
        generic_excluded = sum(
            1 for em in campaign.entity_memberships if em.is_generic_infrastructure
        )

        verified_ev_inc = 0
        if unique_inc_ids:
            ev_stmt = sa.select(sa.func.count(sa.distinct(EvidenceItem.incident_id))).where(
                EvidenceItem.incident_id.in_(unique_inc_ids),
                EvidenceItem.integrity_status == IntegrityStatus.VERIFIED.value,
                EvidenceItem.deleted_at.is_(None),
            )
            verified_ev_inc = int((await db.execute(ev_stmt)).scalar() or 0)

        total_loss_inr = 0.0
        ongoing_cnt = 0
        acc_comp_cnt = 0
        severities: list[int] = []
        for inc in active_incidents:
            if inc.financial_loss_occurred and inc.estimated_loss_amount:
                amt = float(inc.estimated_loss_amount)
                total_loss_inr += amt if inc.currency.upper() == "INR" else amt * 80.0
            if inc.ongoing:
                ongoing_cnt += 1
            if inc.account_access_affected:
                acc_comp_cnt += 1
            severities.append(CATEGORY_BASE_SEVERITY.get(inc.category, 25))

        max_sev = max(severities) if severities else 0
        avg_sev = sum(severities) / len(severities) if severities else 0.0

        inp = CampaignRiskInput(
            campaign_reference=campaign.campaign_reference,
            status=campaign.status,
            confidence_level=campaign.confidence_level,
            unique_incident_count=len(unique_inc_ids),
            non_generic_pivot_count=non_generic_pivots,
            generic_excluded_count=generic_excluded,
            verified_evidence_incident_count=verified_ev_inc,
            total_reported_loss_inr_equiv=round(total_loss_inr, 2),
            ongoing_incident_count=ongoing_cnt,
            account_compromise_incident_count=acc_comp_cnt,
            max_member_severity=max_sev,
            avg_member_severity=round(avg_sev, 2),
        )
        result = evaluate_campaign_risk(inp)
        return await cls._persist_evaluation(
            db=db,
            subject_type=RiskSubjectType.CAMPAIGN.value,
            subject_id=campaign.id,
            subject_reference=campaign.campaign_reference,
            result=result,
            trigger_reason=trigger_reason,
            force_history=force,
        )

    @staticmethod
    async def mark_stale(
        db: AsyncSession,
        subject_type: str,
        subject_id: uuid.UUID,
        reason: str,
    ) -> None:
        """Marks an existing RiskAssessment as stale when underlying inputs mutate."""
        await db.execute(
            sa.update(RiskAssessment)
            .where(
                RiskAssessment.subject_type == subject_type,
                RiskAssessment.subject_id == subject_id,
            )
            .values(is_stale=True, stale_reason=reason, updated_at=datetime.now(UTC))
        )

    @classmethod
    async def apply_override(
        cls,
        db: AsyncSession,
        subject_type: str,
        subject_id: uuid.UUID,
        override_band: str,
        rationale: str,
        analyst: User,
    ) -> RiskAssessment:
        """Applies a controlled analyst override without mutating the engine composite score."""
        if not rationale or len(rationale.strip()) < 10:
            raise ValueError("Analyst override requires a substantive rationale (at least 10 characters).")
        if override_band not in {r.value for r in RiskLevel}:
            raise ValueError(f"Invalid risk band: {override_band}")

        stmt = sa.select(RiskAssessment).where(
            RiskAssessment.subject_type == subject_type,
            RiskAssessment.subject_id == subject_id,
        )
        assessment = (await db.execute(stmt)).scalar_one_or_none()
        if not assessment:
            raise ValueError("Risk assessment not found for subject.")

        now = datetime.now(UTC)
        assessment.is_overridden = True
        assessment.override_risk_band = override_band
        assessment.override_reason = rationale.strip()
        assessment.override_by_id = analyst.id
        assessment.override_at = now
        assessment.updated_at = now

        override_entry = RiskOverride(
            assessment_id=assessment.id,
            analyst_id=analyst.id,
            action=RiskOverrideAction.OVERRIDE.value,
            original_score=assessment.composite_score,
            original_band=assessment.risk_band,
            override_band=override_band,
            rationale=rationale.strip(),
        )
        db.add(override_entry)
        await record_audit_event(
            db=db,
            event_type="risk_assessment_overridden",
            outcome="success",
            actor_id=analyst.id,
            target_id=str(assessment.id),
            details={
                "subject_type": subject_type,
                "subject_reference": assessment.subject_reference,
                "original_band": assessment.risk_band,
                "override_band": override_band,
                "rationale": rationale.strip(),
            },
        )
        await db.flush()
        return assessment

    @classmethod
    async def restore_override(
        cls,
        db: AsyncSession,
        subject_type: str,
        subject_id: uuid.UUID,
        rationale: str,
        analyst: User,
    ) -> RiskAssessment:
        """Restores the engine-generated risk band and logs the restoration."""
        if not rationale or len(rationale.strip()) < 5:
            raise ValueError("Restoring engine assessment requires a brief rationale.")

        stmt = sa.select(RiskAssessment).where(
            RiskAssessment.subject_type == subject_type,
            RiskAssessment.subject_id == subject_id,
        )
        assessment = (await db.execute(stmt)).scalar_one_or_none()
        if not assessment:
            raise ValueError("Risk assessment not found for subject.")

        prev_override = assessment.override_risk_band
        assessment.is_overridden = False
        assessment.is_disputed = False
        assessment.override_risk_band = None
        assessment.override_reason = None
        assessment.override_by_id = None
        assessment.override_at = None
        assessment.updated_at = datetime.now(UTC)

        override_entry = RiskOverride(
            assessment_id=assessment.id,
            analyst_id=analyst.id,
            action=RiskOverrideAction.RESTORE.value,
            original_score=assessment.composite_score,
            original_band=assessment.risk_band,
            override_band=None,
            rationale=f"Restored from '{prev_override}': {rationale.strip()}",
        )
        db.add(override_entry)
        await record_audit_event(
            db=db,
            event_type="risk_assessment_restored",
            outcome="success",
            actor_id=analyst.id,
            target_id=str(assessment.id),
            details={
                "subject_type": subject_type,
                "subject_reference": assessment.subject_reference,
                "restored_band": assessment.risk_band,
                "rationale": rationale.strip(),
            },
        )
        await db.flush()
        return assessment

    @classmethod
    async def dispute_assessment(
        cls,
        db: AsyncSession,
        subject_type: str,
        subject_id: uuid.UUID,
        rationale: str,
        analyst: User,
    ) -> RiskAssessment:
        """Flags an assessment as disputed for secondary analyst review."""
        if not rationale or len(rationale.strip()) < 5:
            raise ValueError("Disputing an assessment requires a rationale.")
        stmt = sa.select(RiskAssessment).where(
            RiskAssessment.subject_type == subject_type,
            RiskAssessment.subject_id == subject_id,
        )
        assessment = (await db.execute(stmt)).scalar_one_or_none()
        if not assessment:
            raise ValueError("Risk assessment not found for subject.")

        assessment.is_disputed = True
        assessment.updated_at = datetime.now(UTC)
        db.add(
            RiskOverride(
                assessment_id=assessment.id,
                analyst_id=analyst.id,
                action=RiskOverrideAction.DISPUTE.value,
                original_score=assessment.composite_score,
                original_band=assessment.risk_band,
                override_band=None,
                rationale=rationale.strip(),
            )
        )
        await record_audit_event(
            db=db,
            event_type="risk_assessment_disputed",
            outcome="success",
            actor_id=analyst.id,
            target_id=str(assessment.id),
            details={"subject_type": subject_type, "rationale": rationale.strip()},
        )
        await db.flush()
        return assessment

    @classmethod
    async def reconcile_all(cls, db: AsyncSession, limit: int = 200) -> dict[str, int]:
        """Idempotently reconciles bounded incidents, active entities, and campaigns."""
        inc_ids = [
            r[0]
            for r in (
                await db.execute(
                    sa.select(IncidentReport.id)
                    .where(IncidentReport.deleted_at.is_(None))
                    .order_by(sa.desc(IncidentReport.submitted_at))
                    .limit(limit)
                )
            ).all()
        ]
        ent_ids = [
            r[0]
            for r in (
                await db.execute(
                    sa.select(GraphEntity.id)
                    .where(GraphEntity.status == EntityStatus.ACTIVE.value)
                    .order_by(sa.desc(GraphEntity.last_seen))
                    .limit(limit)
                )
            ).all()
        ]
        camp_ids = [
            r[0]
            for r in (
                await db.execute(
                    sa.select(Campaign.id)
                    .where(Campaign.is_archived.is_(False))
                    .order_by(sa.desc(Campaign.last_observed_at))
                    .limit(limit)
                )
            ).all()
        ]

        inc_done = 0
        for iid in inc_ids:
            if await cls.assess_incident(db, iid, trigger_reason="reconciliation"):
                inc_done += 1

        ent_done = 0
        for eid in ent_ids:
            if await cls.assess_entity(db, eid, trigger_reason="reconciliation"):
                ent_done += 1

        camp_done = 0
        for cid in camp_ids:
            if await cls.assess_campaign(db, cid, trigger_reason="reconciliation"):
                camp_done += 1

        return {
            "incidents_evaluated": inc_done,
            "entities_evaluated": ent_done,
            "campaigns_evaluated": camp_done,
        }

    @staticmethod
    async def get_telemetry(db: AsyncSession) -> dict[str, Any]:
        """Computes authentic risk telemetry metrics from actual database records."""
        total_incidents = int(
            (await db.execute(sa.select(sa.func.count(IncidentReport.id)).where(IncidentReport.deleted_at.is_(None)))).scalar() or 0
        )

        inc_assessments = (
            await db.execute(
                sa.select(RiskAssessment).where(RiskAssessment.subject_type == RiskSubjectType.INCIDENT.value)
            )
        ).scalars().all()

        band_counts = {
            RiskLevel.CRITICAL.value: 0,
            RiskLevel.HIGH.value: 0,
            RiskLevel.MODERATE.value: 0,
            RiskLevel.LOW.value: 0,
            RiskLevel.INFORMATIONAL.value: 0,
        }
        overridden_count = 0
        disputed_count = 0
        stale_count = 0
        high_urgency_count = 0

        for a in inc_assessments:
            effective_band = a.override_risk_band if (a.is_overridden and a.override_risk_band) else a.risk_band
            band_counts[effective_band] = band_counts.get(effective_band, 0) + 1
            if a.is_overridden:
                overridden_count += 1
            if a.is_disputed:
                disputed_count += 1
            if a.is_stale:
                stale_count += 1
            if a.urgency_level in ("high", "critical"):
                high_urgency_count += 1

        coverage_pct = round((len(inc_assessments) / total_incidents) * 100.0, 1) if total_incidents > 0 else 0.0

        recent_changes_count = int(
            (await db.execute(sa.select(sa.func.count(RiskAssessmentHistory.id)).where(RiskAssessmentHistory.score_delta != 0))).scalar()
            or 0
        )

        return {
            "engine_version": ENGINE_VERSION,
            "total_incidents": total_incidents,
            "assessed_incidents": len(inc_assessments),
            "coverage_percentage": coverage_pct,
            "band_distribution": band_counts,
            "critical_and_high_count": band_counts["critical"] + band_counts["high"],
            "high_urgency_count": high_urgency_count,
            "overridden_count": overridden_count,
            "disputed_count": disputed_count,
            "stale_count": stale_count,
            "recent_score_changes_count": recent_changes_count,
        }
