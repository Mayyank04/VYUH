"""Campaign Analysis, Candidate Detection, Explanation Generation, and Lifecycle Service for VYUH."""

import secrets
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.campaign import (
    Campaign,
    CampaignCandidateExplanation,
    CampaignDetectionRun,
    CampaignEntityMembership,
    CampaignIncidentMembership,
)
from app.models.enums import (
    CampaignDetectionSource,
    CampaignEntityRole,
    CampaignMembershipStatus,
    CampaignMembershipType,
    CampaignStatus,
    DetectionRunMode,
    DetectionRunStatus,
    EntityType,
    GraphRelationshipType,
    SignalSpecificity,
)
from app.models.incident import IncidentReport
from app.models.threatgraph import GraphEntity, GraphRelationship
from app.services.audit_service import record_audit_event
from app.services.campaign_rules import CampaignRulesEngine


def _ensure_utc(dt: datetime | None) -> datetime:
    """Ensures a datetime is UTC-aware for SQLite and PostgreSQL compatibility."""
    if dt is None:
        return datetime.now(UTC)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


class CampaignService:
    """Core intelligence engine for explainable campaign candidate detection, clustering, and analyst review."""

    ALGORITHM_VERSION = "v1.0.0"

    @staticmethod
    def generate_campaign_reference() -> str:
        """Generates an opaque, neutral reference ID: VYUH-CMP-YYYY-XXXXXX."""
        year = datetime.now(UTC).strftime("%Y")
        rand_token = secrets.token_hex(3).upper()
        return f"VYUH-CMP-{year}-{rand_token}"

    @staticmethod
    def generate_detection_run_reference() -> str:
        """Generates an opaque reference for a detection run: RUN-YYYY-XXXXXX."""
        year = datetime.now(UTC).strftime("%Y")
        rand_token = secrets.token_hex(3).upper()
        return f"RUN-{year}-{rand_token}"

    @classmethod
    def _generate_neutral_title(cls, pivot_entity: GraphEntity) -> str:
        """Generates an objective, neutral cluster title without personal or criminal attribution."""
        etype = pivot_entity.entity_type
        val = pivot_entity.safe_display_value

        if etype == EntityType.UPI_ID.value:
            return f"Payment Identifier Cluster: {val}"
        elif etype == EntityType.DOMAIN.value:
            return f"Shared Domain Cluster: {val}"
        elif etype == EntityType.URL.value:
            return f"Phishing URL Cluster: {val}"
        elif etype == EntityType.PHONE.value:
            return f"Contact Channel Cluster: {val}"
        elif etype == EntityType.CRYPTO_ADDRESS.value:
            return f"Cryptocurrency Asset Cluster: {val}"
        elif etype == EntityType.ORGANIZATION_BRAND.value:
            return f"Brand Impersonation Cluster: {val}"
        else:
            return f"Infrastructure Cluster: {val}"

    # -------------------------------------------------------------------------
    # Detection & Reconciliation Engine
    # -------------------------------------------------------------------------

    @classmethod
    async def run_detection(
        cls,
        db: AsyncSession,
        run_mode: str = DetectionRunMode.FULL_RECONCILE.value,
        initiator_id: uuid.UUID | None = None,
        time_window_days: int = 90,
    ) -> CampaignDetectionRun:
        """Executes the deterministic campaign candidate detection engine across the graph."""
        start_time = time.perf_counter()
        now = datetime.now(UTC)
        cutoff_date = now - timedelta(days=time_window_days)

        # 1. Initialize Detection Run Record
        run_record = CampaignDetectionRun(
            run_reference=cls.generate_detection_run_reference(),
            algorithm_version=cls.ALGORITHM_VERSION,
            run_mode=run_mode,
            status=DetectionRunStatus.RUNNING.value,
            configuration={"time_window_days": time_window_days, "algorithm_version": cls.ALGORITHM_VERSION},
            started_at=now,
            initiated_by_id=initiator_id,
        )
        db.add(run_record)
        await db.flush()

        candidates_generated = 0
        candidates_updated = 0
        groups_rejected_by_rules = 0
        evaluated_incidents_set = set()
        evaluated_entities_set = set()

        try:
            # 2. Query all active Incident-to-Entity relationships
            # Relationships where relationship_type in (OBSERVED_IN_REPORT, SHARES_IDENTIFIER, CONTACTS_PHONE, USES_DOMAIN)
            rel_stmt = (
                sa.select(GraphRelationship)
                .where(
                    GraphRelationship.is_dismissed.is_(False),
                    GraphRelationship.last_observed >= cutoff_date,
                    GraphRelationship.relationship_type.in_([
                        GraphRelationshipType.OBSERVED_IN_REPORT.value,
                        GraphRelationshipType.SHARES_IDENTIFIER.value,
                        GraphRelationshipType.CONTACTS_PHONE.value,
                        GraphRelationshipType.USES_DOMAIN.value,
                    ]),
                )
            )
            rel_res = await db.execute(rel_stmt)
            relationships = rel_res.scalars().all()

            # 3. Map entities to connected incident report references
            # Map: entity_id -> set of incident_ids/report_refs
            entity_to_reports: dict[uuid.UUID, set[str]] = {}
            entity_to_rel_ids: dict[uuid.UUID, set[str]] = {}

            for rel in relationships:
                for rep_id in rel.related_report_ids:
                    if rep_id:
                        entity_to_reports.setdefault(rel.target_entity_id, set()).add(rep_id)
                        entity_to_rel_ids.setdefault(rel.target_entity_id, set()).add(str(rel.id))

                        # If source is an indicator (not incident), map it too
                        entity_to_reports.setdefault(rel.source_entity_id, set()).add(rep_id)
                        entity_to_rel_ids.setdefault(rel.source_entity_id, set()).add(str(rel.id))

            # 4. Fetch the GraphEntity records for all candidate pivots
            candidate_entity_ids = [
                eid for eid, reps in entity_to_reports.items() if len(reps) >= 1
            ]
            evaluated_entities_set.update(candidate_entity_ids)

            entities_stmt = sa.select(GraphEntity).where(GraphEntity.id.in_(candidate_entity_ids))
            entities_res = await db.execute(entities_stmt)
            entities_by_id = {e.id: e for e in entities_res.scalars().all()}

            # 5. Group by candidate pivot entities with >= 2 distinct incidents
            for entity_id, report_refs in entity_to_reports.items():
                pivot_entity = entities_by_id.get(entity_id)
                if not pivot_entity:
                    continue

                # Fetch actual IncidentReport records
                inc_stmt = sa.select(IncidentReport).where(IncidentReport.report_reference.in_(report_refs))
                inc_res = await db.execute(inc_stmt)
                incidents = inc_res.scalars().all()

                for inc in incidents:
                    evaluated_incidents_set.add(inc.id)

                # Fetch supporting entities (co-occurring or connected)
                supporting_entities: list[GraphEntity] = []

                # Rule Check: Validate candidate eligibility
                is_eligible, rejection_reason = CampaignRulesEngine.validate_candidate_eligibility(
                    pivot_entity=pivot_entity,
                    incidents=incidents,
                    supporting_entities=supporting_entities,
                )

                if not is_eligible:
                    groups_rejected_by_rules += 1
                    continue

                # 6. Candidate is Eligible: Generate or Update Campaign Candidate
                dedup_sig = f"{pivot_entity.entity_type}:{pivot_entity.normalized_key}"

                existing_camp_stmt = sa.select(Campaign).where(Campaign.dedup_signature == dedup_sig)
                existing_camp_res = await db.execute(existing_camp_stmt)
                campaign = existing_camp_res.scalar_one_or_none()

                first_obs = min(inc.submitted_at for inc in incidents)
                last_obs = max(inc.submitted_at for inc in incidents)

                if campaign:
                    # Update Existing Campaign
                    campaign.incident_count = len(incidents)
                    campaign.last_observed_at = max(_ensure_utc(campaign.last_observed_at), _ensure_utc(last_obs))
                    campaign.first_observed_at = min(_ensure_utc(campaign.first_observed_at), _ensure_utc(first_obs))
                    campaign.detection_run_id = run_record.id
                    campaign.updated_at = now
                    candidates_updated += 1
                else:
                    # Form New Campaign Candidate
                    campaign = Campaign(
                        campaign_reference=cls.generate_campaign_reference(),
                        name=cls._generate_neutral_title(pivot_entity),
                        description=(
                            f"Automated campaign candidate grouping {len(incidents)} incident reports sharing "
                            f"high-specificity indicator {pivot_entity.safe_display_value}."
                        ),
                        status=CampaignStatus.CANDIDATE.value,
                        detection_source=CampaignDetectionSource.AUTOMATED_DETECTION.value,
                        detection_algorithm_version=cls.ALGORITHM_VERSION,
                        detection_run_id=run_record.id,
                        primary_signal_type=f"shared_{pivot_entity.entity_type}",
                        confidence_level="medium",
                        incident_count=len(incidents),
                        entity_count=1 + len(supporting_entities),
                        relationship_count=len(entity_to_rel_ids.get(pivot_entity.id, set())),
                        first_observed_at=_ensure_utc(first_obs),
                        last_observed_at=_ensure_utc(last_obs),
                        dedup_signature=dedup_sig,
                    )
                    db.add(campaign)
                    await db.flush()
                    candidates_generated += 1

                # 7. Sync Incident Memberships (Idempotent)
                for inc in incidents:
                    mem_stmt = sa.select(CampaignIncidentMembership).where(
                        CampaignIncidentMembership.campaign_id == campaign.id,
                        CampaignIncidentMembership.incident_id == inc.id,
                    )
                    mem_res = await db.execute(mem_stmt)
                    existing_mem = mem_res.scalar_one_or_none()

                    if not existing_mem:
                        new_mem = CampaignIncidentMembership(
                            campaign_id=campaign.id,
                            incident_id=inc.id,
                            membership_status=CampaignMembershipStatus.ACTIVE.value,
                            membership_type=CampaignMembershipType.AUTOMATED_DETECTION.value,
                            inclusion_reason=f"Incident report contains shared observable '{pivot_entity.safe_display_value}'.",
                            supporting_entity_ids=[str(pivot_entity.id)],
                            supporting_relationship_ids=list(entity_to_rel_ids.get(pivot_entity.id, set())),
                            detection_run_id=run_record.id,
                            added_at=now,
                        )
                        db.add(new_mem)

                # 8. Sync Pivot Entity Membership (Idempotent)
                ent_mem_stmt = sa.select(CampaignEntityMembership).where(
                    CampaignEntityMembership.campaign_id == campaign.id,
                    CampaignEntityMembership.entity_id == pivot_entity.id,
                )
                ent_mem_res = await db.execute(ent_mem_stmt)
                existing_ent_mem = ent_mem_res.scalar_one_or_none()

                if not existing_ent_mem:
                    new_ent_mem = CampaignEntityMembership(
                        campaign_id=campaign.id,
                        entity_id=pivot_entity.id,
                        entity_role=CampaignEntityRole.PRIMARY_IDENTIFIER.value,
                        is_primary_pivot=True,
                        is_generic_infrastructure=False,
                        membership_type=CampaignMembershipType.AUTOMATED_DETECTION.value,
                        inclusion_reason=f"Primary pivot indicator observed across {len(incidents)} reports.",
                        supporting_incident_ids=[str(inc.id) for inc in incidents],
                        added_at=now,
                    )
                    db.add(new_ent_mem)

                # 9. Generate Candidate Explanations
                await cls._generate_explanations(
                    db=db,
                    campaign=campaign,
                    pivot_entity=pivot_entity,
                    incidents=incidents,
                    rel_ids=list(entity_to_rel_ids.get(pivot_entity.id, set())),
                )

            # 10. Finalize Detection Run
            run_record.status = DetectionRunStatus.COMPLETED.value
            run_record.completed_at = datetime.now(UTC)
            run_record.duration_seconds = round(time.perf_counter() - start_time, 3)
            run_record.incidents_evaluated = len(evaluated_incidents_set)
            run_record.entities_evaluated = len(evaluated_entities_set)
            run_record.candidates_generated = candidates_generated
            run_record.candidates_updated = candidates_updated
            run_record.groups_rejected_by_rules = groups_rejected_by_rules

            await db.commit()
            return run_record

        except Exception as e:
            await db.rollback()
            run_record.status = DetectionRunStatus.FAILED.value
            run_record.completed_at = datetime.now(UTC)
            run_record.duration_seconds = round(time.perf_counter() - start_time, 3)
            run_record.error_summary = str(e)
            db.add(run_record)
            await db.commit()
            raise

    @classmethod
    async def _generate_explanations(
        cls,
        db: AsyncSession,
        campaign: Campaign,
        pivot_entity: GraphEntity,
        incidents: list[IncidentReport],
        rel_ids: list[str],
    ) -> None:
        """Deterministically generates structured explanations for a campaign candidate."""
        # Check if explanation already exists
        exp_stmt = sa.select(CampaignCandidateExplanation).where(
            CampaignCandidateExplanation.campaign_id == campaign.id,
            CampaignCandidateExplanation.rule_identifier == f"shared_{pivot_entity.entity_type}",
        )
        exp_res = await db.execute(exp_stmt)
        if exp_res.scalar_one_or_none():
            return

        report_refs = [inc.report_reference for inc in incidents]
        categories = {inc.category for inc in incidents if inc.category}

        explanation_text = (
            f"This candidate cluster connects {len(incidents)} independent incident reports "
            f"({', '.join(report_refs[:4])}{'...' if len(report_refs) > 4 else ''}) "
            f"sharing the validated indicator '{pivot_entity.safe_display_value}' ({pivot_entity.entity_type}). "
            f"The indicator was extracted directly from citizen report evidence. "
            f"Common reported fraud categories include: {', '.join(categories)}."
        )

        limitations = (
            "This candidate represents shared technical infrastructure observed across incident submissions. "
            "It establishes infrastructure correlation only, and does not provide legal proof of attribution, "
            "common ownership, or criminal responsibility."
        )

        explanation = CampaignCandidateExplanation(
            campaign_id=campaign.id,
            explanation_type=f"shared_{pivot_entity.entity_type}",
            signal_strength="high",
            signal_specificity=SignalSpecificity.HIGH.value,
            explanation_text=explanation_text,
            supporting_entity_ids=[str(pivot_entity.id)],
            supporting_incident_ids=[str(inc.id) for inc in incidents],
            supporting_relationship_ids=rel_ids,
            rule_identifier=f"shared_{pivot_entity.entity_type}",
            rule_version=cls.ALGORITHM_VERSION,
            limitations=limitations,
        )
        db.add(explanation)

    # -------------------------------------------------------------------------
    # Analyst Review & Lifecycle Operations
    # -------------------------------------------------------------------------

    @classmethod
    async def review_campaign(
        cls,
        db: AsyncSession,
        campaign_id: uuid.UUID,
        new_status: str,
        analyst_id: uuid.UUID,
        rationale: str,
    ) -> Campaign:
        """Executes an authorized analyst lifecycle review (confirm, reject, monitor, etc.)."""
        stmt = (
            sa.select(Campaign)
            .options(
                selectinload(Campaign.incident_memberships),
                selectinload(Campaign.entity_memberships),
                selectinload(Campaign.explanations),
            )
            .where(Campaign.id == campaign_id)
        )
        res = await db.execute(stmt)
        campaign = res.scalar_one_or_none()
        if not campaign:
            raise ValueError(f"Campaign with ID '{campaign_id}' not found.")

        old_status = campaign.status
        campaign.status = new_status
        campaign.reviewed_by_id = analyst_id
        campaign.reviewed_at = datetime.now(UTC)
        campaign.analyst_rationale = rationale

        if new_status == CampaignStatus.MONITORING.value:
            campaign.is_monitored = True
        elif new_status == CampaignStatus.REJECTED.value:
            campaign.rejection_reason = rationale

        # Record immutable audit log
        await record_audit_event(
            db=db,
            event_type="campaign_review_transition",
            actor_id=analyst_id,
            target_id=str(campaign.id),
            outcome="success",
            details={
                "campaign_reference": campaign.campaign_reference,
                "old_status": old_status,
                "new_status": new_status,
                "rationale": rationale,
            },
        )

        await db.commit()
        return campaign

    @classmethod
    async def add_incident_membership(
        cls,
        db: AsyncSession,
        campaign_id: uuid.UUID,
        incident_id: uuid.UUID,
        analyst_id: uuid.UUID,
        rationale: str,
    ) -> CampaignIncidentMembership:
        """Manually links an incident to a campaign cluster."""
        camp_stmt = sa.select(Campaign).where(Campaign.id == campaign_id)
        camp_res = await db.execute(camp_stmt)
        campaign = camp_res.scalar_one_or_none()
        if not campaign:
            raise ValueError("Campaign not found.")

        inc_stmt = sa.select(IncidentReport).where(IncidentReport.id == incident_id)
        inc_res = await db.execute(inc_stmt)
        incident = inc_res.scalar_one_or_none()
        if not incident:
            raise ValueError("Incident report not found.")

        mem_stmt = sa.select(CampaignIncidentMembership).where(
            CampaignIncidentMembership.campaign_id == campaign_id,
            CampaignIncidentMembership.incident_id == incident_id,
        )
        mem_res = await db.execute(mem_stmt)
        membership = mem_res.scalar_one_or_none()

        now = datetime.now(UTC)
        if membership:
            membership.membership_status = CampaignMembershipStatus.ACTIVE.value
            membership.removed_at = None
            membership.analyst_rationale = rationale
        else:
            membership = CampaignIncidentMembership(
                campaign_id=campaign_id,
                incident_id=incident_id,
                membership_status=CampaignMembershipStatus.ACTIVE.value,
                membership_type=CampaignMembershipType.MANUAL_ANALYST.value,
                inclusion_reason=rationale,
                supporting_entity_ids=[],
                supporting_relationship_ids=[],
                added_by_id=analyst_id,
                added_at=now,
                analyst_rationale=rationale,
            )
            db.add(membership)

        # Update campaign incident count
        count_stmt = sa.select(sa.func.count(CampaignIncidentMembership.id)).where(
            CampaignIncidentMembership.campaign_id == campaign_id,
            CampaignIncidentMembership.membership_status == CampaignMembershipStatus.ACTIVE.value,
        )
        campaign.incident_count = (await db.execute(count_stmt)).scalar_one() + 1
        campaign.updated_at = now

        await record_audit_event(
            db=db,
            event_type="campaign_add_incident_membership",
            actor_id=analyst_id,
            target_id=str(campaign_id),
            outcome="success",
            details={"incident_id": str(incident_id), "rationale": rationale},
        )

        await db.commit()
        return membership

    @classmethod
    async def remove_incident_membership(
        cls,
        db: AsyncSession,
        campaign_id: uuid.UUID,
        incident_id: uuid.UUID,
        analyst_id: uuid.UUID,
        rationale: str,
    ) -> CampaignIncidentMembership:
        """Manually disassociates an incident from a campaign cluster."""
        mem_stmt = sa.select(CampaignIncidentMembership).where(
            CampaignIncidentMembership.campaign_id == campaign_id,
            CampaignIncidentMembership.incident_id == incident_id,
        )
        mem_res = await db.execute(mem_stmt)
        membership = mem_res.scalar_one_or_none()
        if not membership:
            raise ValueError("Membership not found.")

        now = datetime.now(UTC)
        membership.membership_status = CampaignMembershipStatus.REMOVED.value
        membership.removed_at = now
        membership.analyst_rationale = rationale

        # Update campaign incident count
        camp_stmt = sa.select(Campaign).where(Campaign.id == campaign_id)
        campaign = (await db.execute(camp_stmt)).scalar_one_or_none()
        if campaign:
            campaign.incident_count = max(0, campaign.incident_count - 1)
            campaign.updated_at = now

        await record_audit_event(
            db=db,
            event_type="campaign_remove_incident_membership",
            actor_id=analyst_id,
            target_id=str(campaign_id),
            outcome="success",
            details={"incident_id": str(incident_id), "rationale": rationale},
        )

        await db.commit()
        return membership

    # -------------------------------------------------------------------------
    # Split & Merge Workflows
    # -------------------------------------------------------------------------

    @classmethod
    async def split_campaign(
        cls,
        db: AsyncSession,
        source_campaign_id: uuid.UUID,
        target_incident_ids: list[uuid.UUID],
        new_name: str,
        analyst_id: uuid.UUID,
        rationale: str,
    ) -> Campaign:
        """Splits selected incidents from a campaign into a new candidate cluster transactionally."""
        stmt = (
            sa.select(Campaign)
            .options(selectinload(Campaign.incident_memberships))
            .where(Campaign.id == source_campaign_id)
        )
        source = (await db.execute(stmt)).scalar_one_or_none()
        if not source:
            raise ValueError("Source campaign not found.")

        now = datetime.now(UTC)
        new_camp = Campaign(
            campaign_reference=cls.generate_campaign_reference(),
            name=new_name.strip() or f"Split Cluster: {source.name}",
            description=f"Cluster split from {source.campaign_reference}. Rationale: {rationale}",
            status=CampaignStatus.CANDIDATE.value,
            detection_source=CampaignDetectionSource.ANALYST_CREATED.value,
            detection_algorithm_version=cls.ALGORITHM_VERSION,
            primary_signal_type=source.primary_signal_type,
            confidence_level=source.confidence_level,
            incident_count=len(target_incident_ids),
            entity_count=source.entity_count,
            relationship_count=0,
            first_observed_at=source.first_observed_at,
            last_observed_at=source.last_observed_at,
            dedup_signature=f"split:{uuid.uuid4().hex[:16]}",
            created_by_id=analyst_id,
        )
        db.add(new_camp)
        await db.flush()

        # Repoint incident memberships
        for mem in source.incident_memberships:
            if mem.incident_id in target_incident_ids:
                mem.campaign_id = new_camp.id
                mem.membership_type = CampaignMembershipType.MANUAL_ANALYST.value
                mem.analyst_rationale = f"Moved via campaign split from {source.campaign_reference}: {rationale}"

        source.incident_count = max(0, source.incident_count - len(target_incident_ids))
        source.updated_at = now

        await record_audit_event(
            db=db,
            event_type="campaign_split",
            actor_id=analyst_id,
            target_id=str(source.id),
            outcome="success",
            details={
                "new_campaign_id": str(new_camp.id),
                "new_campaign_reference": new_camp.campaign_reference,
                "split_incidents_count": len(target_incident_ids),
                "rationale": rationale,
            },
        )

        await db.commit()
        return new_camp

    @classmethod
    async def merge_campaigns(
        cls,
        db: AsyncSession,
        source_campaign_id: uuid.UUID,
        target_campaign_id: uuid.UUID,
        analyst_id: uuid.UUID,
        rationale: str,
    ) -> Campaign:
        """Merges a source campaign cluster into a surviving target campaign cluster transactionally."""
        if source_campaign_id == target_campaign_id:
            raise ValueError("Cannot merge a campaign into itself.")

        source = (
            await db.execute(
                sa.select(Campaign)
                .options(selectinload(Campaign.incident_memberships), selectinload(Campaign.entity_memberships))
                .where(Campaign.id == source_campaign_id)
            )
        ).scalar_one_or_none()

        target = (
            await db.execute(
                sa.select(Campaign)
                .options(selectinload(Campaign.incident_memberships), selectinload(Campaign.entity_memberships))
                .where(Campaign.id == target_campaign_id)
            )
        ).scalar_one_or_none()

        if not source or not target:
            raise ValueError("Source or target campaign not found.")

        now = datetime.now(UTC)
        target_inc_ids = {m.incident_id for m in target.incident_memberships}
        target_ent_ids = {e.entity_id for e in target.entity_memberships}

        # Repoint incident memberships
        for mem in source.incident_memberships:
            if mem.incident_id not in target_inc_ids:
                mem.campaign_id = target.id
                mem.analyst_rationale = f"Merged from {source.campaign_reference}: {rationale}"
            else:
                await db.delete(mem)

        # Repoint entity memberships
        for ent_mem in source.entity_memberships:
            if ent_mem.entity_id not in target_ent_ids:
                ent_mem.campaign_id = target.id
            else:
                await db.delete(ent_mem)

        # Update source status to ARCHIVED
        source.status = CampaignStatus.ARCHIVED.value
        source.is_archived = True
        source.analyst_rationale = f"Subsumed into {target.campaign_reference}. Rationale: {rationale}"
        source.updated_at = now

        # Recompute target counts
        target.first_observed_at = min(_ensure_utc(target.first_observed_at), _ensure_utc(source.first_observed_at))
        target.last_observed_at = max(_ensure_utc(target.last_observed_at), _ensure_utc(source.last_observed_at))
        target.updated_at = now

        await record_audit_event(
            db=db,
            event_type="campaign_merge",
            actor_id=analyst_id,
            target_id=str(target.id),
            outcome="success",
            details={
                "subsumed_campaign_id": str(source.id),
                "subsumed_reference": source.campaign_reference,
                "surviving_reference": target.campaign_reference,
                "rationale": rationale,
            },
        )

        await db.commit()
        return target

    # -------------------------------------------------------------------------
    # Telemetry and Query Methods
    # -------------------------------------------------------------------------

    @classmethod
    async def get_telemetry_stats(cls, db: AsyncSession) -> dict[str, Any]:
        """Calculates authentic, real-time campaign intelligence metrics."""
        status_counts_stmt = sa.select(Campaign.status, sa.func.count(Campaign.id)).group_by(Campaign.status)
        status_counts = dict((await db.execute(status_counts_stmt)).all())

        total_campaigns = sum(status_counts.values())
        active_candidates = status_counts.get(CampaignStatus.CANDIDATE.value, 0)
        confirmed_campaigns = status_counts.get(CampaignStatus.CONFIRMED.value, 0)
        under_review = status_counts.get(CampaignStatus.UNDER_REVIEW.value, 0)
        rejected_candidates = status_counts.get(CampaignStatus.REJECTED.value, 0)
        monitored_campaigns = status_counts.get(CampaignStatus.MONITORING.value, 0)

        # Count total distinct incidents grouped into campaigns
        graphed_incidents_stmt = sa.select(
            sa.func.count(sa.distinct(CampaignIncidentMembership.incident_id))
        ).where(CampaignIncidentMembership.membership_status == CampaignMembershipStatus.ACTIVE.value)
        total_graphed_incidents = (await db.execute(graphed_incidents_stmt)).scalar_one()

        # Latest detection run
        latest_run_stmt = sa.select(CampaignDetectionRun).order_by(sa.desc(CampaignDetectionRun.started_at)).limit(1)
        latest_run = (await db.execute(latest_run_stmt)).scalar_one_or_none()

        return {
            "total_campaigns": total_campaigns,
            "active_candidates": active_candidates,
            "confirmed_campaigns": confirmed_campaigns,
            "under_review": under_review,
            "rejected_candidates": rejected_candidates,
            "monitored_campaigns": monitored_campaigns,
            "total_graphed_incidents": total_graphed_incidents,
            "latest_detection_run": {
                "run_reference": latest_run.run_reference if latest_run else None,
                "status": latest_run.status if latest_run else "never_run",
                "completed_at": latest_run.completed_at.isoformat() if latest_run and latest_run.completed_at else None,
                "duration_seconds": latest_run.duration_seconds if latest_run else None,
                "candidates_generated": latest_run.candidates_generated if latest_run else 0,
                "groups_rejected_by_rules": latest_run.groups_rejected_by_rules if latest_run else 0,
            }
            if latest_run
            else None,
        }

    @classmethod
    async def get_campaign_graph(cls, db: AsyncSession, campaign_id: uuid.UUID) -> dict[str, Any]:
        """Constructs an interactive SVG-ready subgraph for a single campaign cluster."""
        camp_stmt = (
            sa.select(Campaign)
            .options(
                selectinload(Campaign.incident_memberships).selectinload(CampaignIncidentMembership.incident),
                selectinload(Campaign.entity_memberships).selectinload(CampaignEntityMembership.entity),
            )
            .where(Campaign.id == campaign_id)
        )
        campaign = (await db.execute(camp_stmt)).scalar_one_or_none()
        if not campaign:
            raise ValueError("Campaign not found.")

        nodes = []
        edges = []

        # 1. Central Campaign Node
        camp_node_id = f"camp-{campaign.id}"
        nodes.append({
            "id": camp_node_id,
            "entity_reference": campaign.campaign_reference,
            "entity_type": "campaign",
            "label": campaign.name,
            "safe_label": campaign.name,
            "degree": len(campaign.incident_memberships) + len(campaign.entity_memberships),
            "report_count": campaign.incident_count,
            "risk_score": 75 if campaign.status == CampaignStatus.CONFIRMED.value else 50,
            "status": campaign.status,
            "verification_status": "analyst_verified" if campaign.status == CampaignStatus.CONFIRMED.value else "unverified",
        })

        # 2. Incident Nodes and Edges to Campaign
        for mem in campaign.incident_memberships:
            if mem.membership_status != CampaignMembershipStatus.ACTIVE.value:
                continue
            inc = mem.incident
            inc_node_id = f"inc-{inc.id}"
            nodes.append({
                "id": inc_node_id,
                "entity_reference": inc.report_reference,
                "entity_type": "incident",
                "label": inc.report_reference,
                "safe_label": inc.report_reference,
                "degree": 1,
                "report_count": 1,
                "risk_score": 60,
                "status": inc.status,
                "verification_status": "reported",
            })
            edges.append({
                "id": f"edge-{mem.id}",
                "relationship_reference": f"MEM-{mem.id.hex[:6].upper()}",
                "source": camp_node_id,
                "target": inc_node_id,
                "relationship_type": "includes_incident",
                "label": "Member Incident",
                "confidence": "high",
                "confidence_explanation": mem.inclusion_reason,
                "is_dismissed": False,
                "analyst_reviewed_state": "confirmed",
                "report_count": 1,
            })

        # 3. Entity Nodes and Edges to Campaign
        for ent_mem in campaign.entity_memberships:
            ent = ent_mem.entity
            ent_node_id = f"ent-{ent.id}"
            nodes.append({
                "id": ent_node_id,
                "entity_reference": ent.entity_reference,
                "entity_type": ent.entity_type,
                "label": ent.canonical_value,
                "safe_label": ent.safe_display_value,
                "degree": ent.observation_count,
                "report_count": ent.report_count,
                "risk_score": ent.risk_score,
                "status": ent.status,
                "verification_status": ent.verification_status,
                "is_primary_pivot": ent_mem.is_primary_pivot,
            })
            edges.append({
                "id": f"edge-ent-{ent_mem.id}",
                "relationship_reference": f"REL-{ent_mem.id.hex[:6].upper()}",
                "source": camp_node_id,
                "target": ent_node_id,
                "relationship_type": "shares_infrastructure",
                "label": "Primary Pivot" if ent_mem.is_primary_pivot else "Supporting Entity",
                "confidence": "high",
                "confidence_explanation": ent_mem.inclusion_reason,
                "is_dismissed": False,
                "analyst_reviewed_state": "confirmed",
                "report_count": ent.report_count,
            })

        return {
            "campaign": {
                "id": str(campaign.id),
                "reference": campaign.campaign_reference,
                "name": campaign.name,
                "status": campaign.status,
            },
            "nodes": nodes,
            "edges": edges,
        }
