"""Core service handling incident report lifecycle, indicator extraction, analyst triage, notes, and audit."""

import uuid

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import (
    IncidentPriority,
    IncidentStatus,
    ReportNoteType,
    UserRole,
)
from app.models.incident import (
    IncidentReport,
    IncidentReportAssignment,
    IncidentReportIndicator,
    IncidentReportNote,
    IncidentReportTimelineEvent,
)
from app.models.user import User
from app.schemas.incident import (
    DuplicateCandidateResponse,
    IncidentNoteResponse,
    IncidentReportCreateRequest,
    IncidentReportDetailResponse,
    IncidentReportListItem,
)
from app.services.incident_intake import (
    DataMinimizer,
    DeterministicSummaryGenerator,
    IncidentIndicatorMapper,
    PriorityClassifier,
    ReferenceIdGenerator,
)

# Governed lifecycle transitions
VALID_STATUS_TRANSITIONS: dict[str, set[str]] = {
    IncidentStatus.SUBMITTED.value: {IncidentStatus.TRIAGE.value, IncidentStatus.CLOSED.value},
    IncidentStatus.TRIAGE.value: {
        IncidentStatus.UNDER_REVIEW.value,
        IncidentStatus.NEEDS_INFORMATION.value,
        IncidentStatus.CLOSED.value,
    },
    IncidentStatus.UNDER_REVIEW.value: {
        IncidentStatus.NEEDS_INFORMATION.value,
        IncidentStatus.ESCALATED.value,
        IncidentStatus.RESOLVED.value,
        IncidentStatus.CLOSED.value,
    },
    IncidentStatus.NEEDS_INFORMATION.value: {
        IncidentStatus.UNDER_REVIEW.value,
        IncidentStatus.RESOLVED.value,
        IncidentStatus.CLOSED.value,
    },
    IncidentStatus.ESCALATED.value: {
        IncidentStatus.UNDER_REVIEW.value,
        IncidentStatus.RESOLVED.value,
        IncidentStatus.CLOSED.value,
    },
    IncidentStatus.RESOLVED.value: {
        IncidentStatus.CLOSED.value,
        IncidentStatus.UNDER_REVIEW.value,
    },
    IncidentStatus.CLOSED.value: {
        IncidentStatus.UNDER_REVIEW.value,
    },
}


class IncidentService:
    """Manages creation, indicator extraction, triage, status workflow, and analyst operations."""

    def __init__(self) -> None:
        self.indicator_mapper = IncidentIndicatorMapper()

    async def create_report(
        self,
        payload: IncidentReportCreateRequest,
        reporter_user: User | None,
        db: AsyncSession,
    ) -> IncidentReport:
        """Sanitizes sensitive secrets, extracts indicators, determines initial priority, and persists."""
        # 1. Data Minimization & Secret Redaction
        clean_desc, desc_redacted = DataMinimizer.sanitize_text(payload.description)
        clean_msg, msg_redacted = DataMinimizer.sanitize_text(payload.message_content)
        redaction_status = "redacted" if (desc_redacted or msg_redacted) else "clean"

        # 2. Collision-resistant Human Reference ID
        reference = ReferenceIdGenerator.generate_reference()
        # Verify uniqueness
        ref_check = await db.execute(
            sa.select(IncidentReport.id).where(IncidentReport.report_reference == reference)
        )
        if ref_check.scalar_one_or_none():
            reference = ReferenceIdGenerator.generate_reference()

        # 3. Initial Priority Classification
        priority, priority_reason = PriorityClassifier.evaluate_priority(
            category=payload.category,
            ongoing=payload.ongoing,
            financial_loss_occurred=payload.financial_loss_occurred,
            estimated_loss_amount=payload.estimated_loss_amount,
            account_access_affected=payload.account_access_affected,
            personal_data_exposed=payload.personal_data_exposed,
        )

        # 4. Indicator Extraction & Provenance Mapping (reusing Phase 3 engine)
        extracted_indicators = self.indicator_mapper.extract_from_report(
            description=clean_desc,
            message_content=clean_msg,
            target_url=payload.target_url,
            suspected_sender=payload.suspected_sender,
            affected_service=payload.affected_service,
        )

        # 5. Deterministic Summary Assembly
        summary = DeterministicSummaryGenerator.generate_summary(
            category=payload.category,
            title=payload.title,
            channel=payload.channel,
            ongoing=payload.ongoing,
            financial_loss_occurred=payload.financial_loss_occurred,
            estimated_loss_amount=payload.estimated_loss_amount,
            currency=payload.currency,
            indicators_count=len(extracted_indicators),
            affected_service=payload.affected_service,
        )

        # 6. Build IncidentReport model
        report = IncidentReport(
            report_reference=reference,
            reporter_user_id=reporter_user.id if reporter_user else None,
            category=payload.category.value,
            category_other_description=payload.category_other_description,
            title=payload.title,
            description=clean_desc,
            incident_time=payload.incident_time,
            timezone=payload.timezone,
            ongoing=payload.ongoing,
            channel=payload.channel.value,
            affected_service=payload.affected_service,
            suspected_sender=payload.suspected_sender,
            message_content=clean_msg or None,
            target_url=payload.target_url or None,
            financial_loss_occurred=payload.financial_loss_occurred,
            estimated_loss_amount=payload.estimated_loss_amount,
            currency=payload.currency,
            payment_method=payload.payment_method,
            transaction_time=payload.transaction_time,
            funds_recovered=payload.funds_recovered,
            account_access_affected=payload.account_access_affected,
            personal_data_exposed=payload.personal_data_exposed,
            device_affected=payload.device_affected,
            contact_email=str(payload.contact_email) if payload.contact_email else None,
            contact_phone=payload.contact_phone,
            status=IncidentStatus.SUBMITTED.value,
            priority=priority.value,
            priority_reason=priority_reason,
            report_summary=summary,
            redaction_status=redaction_status,
        )
        db.add(report)
        await db.flush()

        # 7. Attach Indicators
        for ind_data in extracted_indicators:
            indicator = IncidentReportIndicator(
                report_id=report.id,
                indicator_type=ind_data["indicator_type"],
                raw_value=ind_data["raw_value"],
                normalized_value=ind_data["normalized_value"],
                defanged_value=ind_data["defanged_value"],
                source_field=ind_data["source_field"],
                context_snippet=ind_data["context_snippet"],
                confidence=ind_data["confidence"],
            )
            db.add(indicator)

        # 8. Record Initial Timeline Milestone
        timeline_event = IncidentReportTimelineEvent(
            report_id=report.id,
            actor_id=reporter_user.id if reporter_user else None,
            event_type="REPORT_SUBMITTED",
            description="Incident report registered and queued for triage review.",
            metadata_json={"reference": reference, "channel": payload.channel.value},
        )
        db.add(timeline_event)

        await db.commit()
        await db.refresh(report)

        # 9. Phase 6 ThreatGraph Ingestion
        try:
            from app.services.graph_sync import GraphSyncService

            await GraphSyncService.sync_incident_report(db, report)
            await db.commit()
        except Exception:
            # Graph ingestion resilience: submission succeeds even if background graph sync is deferred
            pass

        # 10. Phase 8 Initial Risk Assessment
        try:
            from app.services.risk_service import RiskService

            await RiskService.assess_incident(db, report.id, trigger_reason="incident_created")
            await db.commit()
        except Exception:
            # Risk assessment resilience: can also be computed on demand or via reconciliation
            pass

        return await self._load_full_report(report.id, db)  # type: ignore[return-value]

    async def get_citizen_reports(
        self,
        user_id: uuid.UUID,
        page: int,
        page_size: int,
        status_filter: str | None,
        category_filter: str | None,
        db: AsyncSession,
    ) -> tuple[list[IncidentReportListItem], int]:
        """Returns paginated incident reports filed by the authenticated citizen."""
        base_query = sa.select(IncidentReport).where(
            IncidentReport.reporter_user_id == user_id,
            IncidentReport.deleted_at.is_(None),
        )

        if status_filter:
            base_query = base_query.where(IncidentReport.status == status_filter)
        if category_filter:
            base_query = base_query.where(IncidentReport.category == category_filter)

        count_stmt = sa.select(sa.func.count()).select_from(base_query.subquery())
        total = (await db.execute(count_stmt)).scalar() or 0

        stmt = (
            base_query.order_by(IncidentReport.submitted_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .options(selectinload(IncidentReport.indicators))
        )
        reports = (await db.execute(stmt)).scalars().all()

        items = [
            IncidentReportListItem(
                id=r.id,
                report_reference=r.report_reference,
                category=r.category,  # type: ignore[arg-type]
                title=r.title,
                status=r.status,  # type: ignore[arg-type]
                priority=r.priority,  # type: ignore[arg-type]
                ongoing=r.ongoing,
                financial_loss_occurred=r.financial_loss_occurred,
                estimated_loss_amount=float(r.estimated_loss_amount) if r.estimated_loss_amount is not None else None,
                currency=r.currency,
                channel=r.channel,  # type: ignore[arg-type]
                indicators_count=len(r.indicators),
                submitted_at=r.submitted_at,
                assigned_analyst_name=None,  # Citizens do not need analyst internals
            )
            for r in reports
        ]

        return items, total

    async def get_citizen_report_by_id(
        self,
        report_id: uuid.UUID,
        user_id: uuid.UUID,
        db: AsyncSession,
    ) -> IncidentReportDetailResponse | None:
        """Retrieves an incident report for the citizen reporter, omitting private analyst notes."""
        report = await self._load_full_report(report_id, db)
        if not report or report.reporter_user_id != user_id or report.deleted_at is not None:
            return None

        # Build response with notes and duplicate candidates omitted for citizen privacy
        detail = IncidentReportDetailResponse.model_validate(report)
        detail.notes = []
        detail.duplicate_candidates = []
        return detail

    async def delete_citizen_report(
        self,
        report_id: uuid.UUID,
        user_id: uuid.UUID,
        db: AsyncSession,
    ) -> bool:
        """Allows citizen to remove their incident report."""
        stmt = sa.select(IncidentReport).where(
            IncidentReport.id == report_id,
            IncidentReport.reporter_user_id == user_id,
            IncidentReport.deleted_at.is_(None),
        )
        report = (await db.execute(stmt)).scalar_one_or_none()
        if not report:
            return False

        await db.delete(report)
        await db.commit()
        return True

    async def get_analyst_queue(
        self,
        page: int,
        page_size: int,
        status_filter: str | None,
        priority_filter: str | None,
        category_filter: str | None,
        search_query: str | None,
        db: AsyncSession,
    ) -> tuple[list[IncidentReportListItem], int]:
        """Returns paginated, filterable incident queue for authorized analyst triage."""
        base_query = sa.select(IncidentReport).where(IncidentReport.deleted_at.is_(None))

        if status_filter:
            base_query = base_query.where(IncidentReport.status == status_filter)
        if priority_filter:
            base_query = base_query.where(IncidentReport.priority == priority_filter)
        if category_filter:
            base_query = base_query.where(IncidentReport.category == category_filter)
        if search_query:
            term = f"%{search_query.strip()}%"
            base_query = base_query.where(
                sa.or_(
                    IncidentReport.report_reference.ilike(term),
                    IncidentReport.title.ilike(term),
                    IncidentReport.affected_service.ilike(term),
                )
            )

        count_stmt = sa.select(sa.func.count()).select_from(base_query.subquery())
        total = (await db.execute(count_stmt)).scalar() or 0

        # Sort order: URGENT / HIGH priority first, then submitted_at desc
        stmt = (
            base_query.order_by(
                sa.case(
                    (IncidentReport.priority == IncidentPriority.URGENT.value, 1),
                    (IncidentReport.priority == IncidentPriority.HIGH.value, 2),
                    (IncidentReport.priority == IncidentPriority.NORMAL.value, 3),
                    else_=4,
                ),
                IncidentReport.submitted_at.desc(),
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
            .options(
                selectinload(IncidentReport.indicators),
                selectinload(IncidentReport.assigned_analyst),
            )
        )
        reports = (await db.execute(stmt)).scalars().all()

        items = [
            IncidentReportListItem(
                id=r.id,
                report_reference=r.report_reference,
                category=r.category,  # type: ignore[arg-type]
                title=r.title,
                status=r.status,  # type: ignore[arg-type]
                priority=r.priority,  # type: ignore[arg-type]
                ongoing=r.ongoing,
                financial_loss_occurred=r.financial_loss_occurred,
                estimated_loss_amount=float(r.estimated_loss_amount) if r.estimated_loss_amount is not None else None,
                currency=r.currency,
                channel=r.channel,  # type: ignore[arg-type]
                indicators_count=len(r.indicators),
                submitted_at=r.submitted_at,
                assigned_analyst_name=r.assigned_analyst.display_name if r.assigned_analyst else None,
            )
            for r in reports
        ]

        return items, total

    async def get_analyst_report_by_id(
        self,
        report_id: uuid.UUID,
        db: AsyncSession,
    ) -> IncidentReportDetailResponse | None:
        """Retrieves full report details for authorized analysts, including notes and duplicate matches."""
        report = await self._load_full_report(report_id, db)
        if not report or report.deleted_at is not None:
            return None

        # Build response
        detail = IncidentReportDetailResponse.model_validate(report)
        detail.assigned_analyst_name = (
            report.assigned_analyst.display_name if report.assigned_analyst else None
        )

        # Populate internal notes with author names
        detail.notes = [
            IncidentNoteResponse(
                id=n.id,
                note_type=n.note_type,  # type: ignore[arg-type]
                content=n.content,
                author_id=n.author_id,
                author_name=n.author.display_name if n.author else None,
                created_at=n.created_at,
                updated_at=n.updated_at,
            )
            for n in report.notes
        ]

        # Calculate duplicate candidates foundation
        detail.duplicate_candidates = await self.find_duplicate_candidates(report, db)
        return detail

    async def update_status(
        self,
        report_id: uuid.UUID,
        new_status: IncidentStatus,
        reason: str,
        actor: User,
        db: AsyncSession,
    ) -> IncidentReport:
        """Enforces lifecycle transition rules and records auditable timeline event."""
        report = await db.get(IncidentReport, report_id)
        if not report:
            raise ValueError("Report not found.")

        current = report.status
        target = new_status.value

        # Enforce transition rules
        allowed_targets = VALID_STATUS_TRANSITIONS.get(current, set())
        if target not in allowed_targets:
            raise ValueError(
                f"Invalid status transition from [{current.upper()}] to [{target.upper()}]. "
                f"Permitted transitions: {sorted(list(allowed_targets))}."
            )

        report.status = target
        event = IncidentReportTimelineEvent(
            report_id=report.id,
            actor_id=actor.id,
            event_type="STATUS_CHANGED",
            description=f"Status transitioned from [{current.upper()}] to [{target.upper()}]: {reason}",
            metadata_json={"previous_status": current, "new_status": target, "reason": reason},
        )
        db.add(event)
        await db.commit()

        return await self._load_full_report(report.id, db)  # type: ignore[return-value]

    async def update_priority(
        self,
        report_id: uuid.UUID,
        new_priority: IncidentPriority,
        reason: str,
        actor: User,
        db: AsyncSession,
    ) -> IncidentReport:
        """Overrides incident priority tier with mandatory audit justification."""
        report = await db.get(IncidentReport, report_id)
        if not report:
            raise ValueError("Report not found.")

        old_priority = report.priority
        report.priority = new_priority.value
        report.priority_reason = reason

        event = IncidentReportTimelineEvent(
            report_id=report.id,
            actor_id=actor.id,
            event_type="PRIORITY_OVERRIDDEN",
            description=f"Priority adjusted from [{old_priority.upper()}] to [{new_priority.value.upper()}]: {reason}",
            metadata_json={"previous_priority": old_priority, "new_priority": new_priority.value, "reason": reason},
        )
        db.add(event)
        await db.commit()

        return await self._load_full_report(report.id, db)  # type: ignore[return-value]

    async def add_note(
        self,
        report_id: uuid.UUID,
        note_type: ReportNoteType,
        content: str,
        author: User,
        db: AsyncSession,
    ) -> IncidentReportNote:
        """Adds a private investigation note visible exclusively to analysts and administrators."""
        report = await db.get(IncidentReport, report_id)
        if not report:
            raise ValueError("Report not found.")

        note = IncidentReportNote(
            report_id=report.id,
            author_id=author.id,
            note_type=note_type.value,
            content=content.strip(),
        )
        db.add(note)

        # Timeline event for auditability (omitting full confidential content from timeline metadata)
        event = IncidentReportTimelineEvent(
            report_id=report.id,
            actor_id=author.id,
            event_type="NOTE_ADDED",
            description=f"Internal analyst note added [{note_type.value.upper()}].",
            metadata_json={"note_type": note_type.value},
        )
        db.add(event)
        await db.commit()
        await db.refresh(note)
        return note

    async def assign_analyst(
        self,
        report_id: uuid.UUID,
        analyst_id: uuid.UUID | None,
        reason: str | None,
        assigned_by: User,
        db: AsyncSession,
    ) -> IncidentReport:
        """Assigns an incident report to an analyst or unassigns it."""
        report = await db.get(IncidentReport, report_id)
        if not report:
            raise ValueError("Report not found.")

        target_analyst = None
        if analyst_id:
            target_analyst = await db.get(User, analyst_id)
            if not target_analyst or target_analyst.role not in (
                UserRole.ANALYST.value,
                UserRole.ADMINISTRATOR.value,
            ):
                raise ValueError("Selected user is not an authorized cybersecurity analyst.")

        report.assigned_analyst_id = analyst_id

        # Record assignment log
        assignment = IncidentReportAssignment(
            report_id=report.id,
            analyst_id=analyst_id,
            assigned_by_id=assigned_by.id,
            reason=reason,
            status="active" if analyst_id else "unassigned",
        )
        db.add(assignment)

        desc = (
            f"Assigned to analyst {target_analyst.display_name}."
            if target_analyst
            else "Incident unassigned."
        )
        if reason:
            desc += f" Reason: {reason}"

        event = IncidentReportTimelineEvent(
            report_id=report.id,
            actor_id=assigned_by.id,
            event_type="ANALYST_ASSIGNED",
            description=desc,
            metadata_json={"analyst_id": str(analyst_id) if analyst_id else None},
        )
        db.add(event)
        await db.commit()

        return await self._load_full_report(report.id, db)  # type: ignore[return-value]

    async def find_duplicate_candidates(
        self,
        report: IncidentReport,
        db: AsyncSession,
    ) -> list[DuplicateCandidateResponse]:
        """Identifies potential duplicate incident reports based on shared indicators and category signals."""
        # Collect normalized indicator values from current report
        norm_indicators = [ind.normalized_value for ind in report.indicators]
        if not norm_indicators and not report.affected_service:
            return []

        candidates: list[DuplicateCandidateResponse] = []

        # Find other reports sharing any normalized indicators
        if norm_indicators:
            stmt = (
                sa.select(
                    IncidentReportIndicator.report_id,
                    sa.func.count(IncidentReportIndicator.id).label("match_count"),
                )
                .where(
                    IncidentReportIndicator.normalized_value.in_(norm_indicators),
                    IncidentReportIndicator.report_id != report.id,
                )
                .group_by(IncidentReportIndicator.report_id)
                .having(sa.func.count(IncidentReportIndicator.id) >= 1)
            )
            matches = (await db.execute(stmt)).all()

            for match_report_id, match_count in matches:
                other_report = await db.get(IncidentReport, match_report_id)
                if not other_report or other_report.deleted_at is not None:
                    continue

                signals = [f"{match_count} shared indicator(s)"]
                if other_report.category == report.category:
                    signals.append("Same incident category")
                if other_report.affected_service and other_report.affected_service.lower() == (report.affected_service or "").lower():
                    signals.append(f"Same targeted service ({other_report.affected_service})")

                confidence = "high" if match_count >= 2 else "medium"

                candidates.append(
                    DuplicateCandidateResponse(
                        report_id=other_report.id,
                        report_reference=other_report.report_reference,
                        shared_indicators_count=match_count,
                        matching_signals=signals,
                        confidence=confidence,
                    )
                )

        return candidates[:5]  # Limit to top 5 candidates

    async def _load_full_report(self, report_id: uuid.UUID, db: AsyncSession) -> IncidentReport | None:
        """Internal helper loading report with all eager-loaded relationships."""
        stmt = (
            sa.select(IncidentReport)
            .where(IncidentReport.id == report_id)
            .options(
                selectinload(IncidentReport.indicators),
                selectinload(IncidentReport.timeline).selectinload(IncidentReportTimelineEvent.actor),
                selectinload(IncidentReport.notes).selectinload(IncidentReportNote.author),
                selectinload(IncidentReport.assigned_analyst),
                selectinload(IncidentReport.reporter),
            )
        )
        res = await db.execute(stmt)
        return res.scalar_one_or_none()
