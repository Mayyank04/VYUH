"""Evidence Vault lifecycle, cryptographic verification, and chain-of-custody service."""

import hashlib
import json
import uuid
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.enums import CustodyAction, EvidenceCategory, EvidenceStatus, IntegrityStatus, UserRole
from app.models.evidence import EvidenceCustodyEvent, EvidenceItem
from app.models.incident import IncidentReport
from app.models.user import User
from app.schemas.evidence import (
    CustodyChainVerificationResponse,
    EvidenceVerificationResultResponse,
)
from app.services.evidence_storage import EvidenceStorageError, evidence_storage
from app.services.evidence_validation import EvidenceReferenceGenerator, ValidatedEvidenceFile


class EvidenceService:
    """Orchestrates evidence storage, verification, custody events, and authorization."""

    @staticmethod
    def _format_canonical_time(dt: datetime) -> str:
        """Formats datetime deterministically across SQLite and PostgreSQL."""
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        else:
            dt = dt.astimezone(UTC)
        return dt.isoformat()

    @staticmethod
    def _compute_event_canonical(
        sequence_number: int,
        evidence_id: uuid.UUID,
        actor_id: uuid.UUID | None,
        actor_role: str,
        action: str,
        event_time_iso: str,
        reason: str | None,
        previous_event_hash: str,
        details: str | None,
    ) -> str:
        """Constructs deterministic canonical string for custody event hashing."""
        actor_str = str(actor_id) if actor_id else "system"
        reason_str = reason or ""
        details_str = details or ""
        return (
            f"{sequence_number}|{evidence_id}|{actor_str}|{actor_role}|{action}|"
            f"{event_time_iso}|{reason_str}|{previous_event_hash}|{details_str}"
        )

    @classmethod
    async def record_custody_event(
        cls,
        db: AsyncSession,
        evidence_id: uuid.UUID,
        actor: User | None,
        action: CustodyAction | str,
        reason: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> EvidenceCustodyEvent:
        """Appends an immutable hash-linked chain-of-custody event."""
        # 1. Fetch latest event for this evidence item
        query = (
            sa.select(EvidenceCustodyEvent)
            .where(EvidenceCustodyEvent.evidence_id == evidence_id)
            .order_by(EvidenceCustodyEvent.sequence_number.desc())
            .limit(1)
        )
        result = await db.execute(query)
        last_event = result.scalar_one_or_none()

        sequence_number = (last_event.sequence_number + 1) if last_event else 1
        previous_event_hash = last_event.event_hash if last_event else ("0" * 64)

        now = datetime.now(UTC)
        now_iso = cls._format_canonical_time(now)
        action_val = action.value if hasattr(action, "value") else str(action)
        actor_role = actor.role if actor else "system"
        actor_id = actor.id if actor else None
        details_json = json.dumps(details, sort_keys=True) if details else None

        canonical = cls._compute_event_canonical(
            sequence_number=sequence_number,
            evidence_id=evidence_id,
            actor_id=actor_id,
            actor_role=actor_role,
            action=action_val,
            event_time_iso=now_iso,
            reason=reason,
            previous_event_hash=previous_event_hash,
            details=details_json,
        )
        event_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

        event = EvidenceCustodyEvent(
            evidence_id=evidence_id,
            actor_id=actor_id,
            actor_role=actor_role,
            action=action_val,
            event_time=now,
            reason=reason,
            previous_event_hash=previous_event_hash,
            event_hash=event_hash,
            sequence_number=sequence_number,
            details=details_json,
        )
        db.add(event)
        await db.flush()
        return event

    @classmethod
    async def verify_custody_chain(
        cls,
        db: AsyncSession,
        evidence_id: uuid.UUID,
    ) -> CustodyChainVerificationResponse:
        """Cryptographically verifies every link in the append-only custody event chain."""
        evidence = await db.get(EvidenceItem, evidence_id)
        if not evidence:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found")

        query = (
            sa.select(EvidenceCustodyEvent)
            .where(EvidenceCustodyEvent.evidence_id == evidence_id)
            .order_by(EvidenceCustodyEvent.sequence_number.asc())
        )
        result = await db.execute(query)
        events = list(result.scalars().all())

        issues: list[str] = []
        now = datetime.now(UTC)

        if not events:
            return CustodyChainVerificationResponse(
                evidence_id=evidence_id,
                evidence_reference=evidence.evidence_reference,
                is_chain_intact=True,
                total_events=0,
                issues=[],
                verified_at=now,
            )

        expected_prev_hash = "0" * 64
        for idx, ev in enumerate(events):
            expected_seq = idx + 1
            if ev.sequence_number != expected_seq:
                issues.append(
                    f"Sequence discontinuity at event {ev.id}: expected {expected_seq}, found {ev.sequence_number}"
                )

            if ev.previous_event_hash != expected_prev_hash:
                issues.append(
                    f"Hash link broken at event sequence {ev.sequence_number}: "
                    f"expected previous {expected_prev_hash[:16]}..., found {ev.previous_event_hash[:16]}..."
                )

            # Recompute canonical hash
            canonical = cls._compute_event_canonical(
                sequence_number=ev.sequence_number,
                evidence_id=ev.evidence_id,
                actor_id=ev.actor_id,
                actor_role=ev.actor_role,
                action=ev.action,
                event_time_iso=cls._format_canonical_time(ev.event_time),
                reason=ev.reason,
                previous_event_hash=ev.previous_event_hash,
                details=ev.details,
            )
            recalculated_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            if recalculated_hash != ev.event_hash:
                issues.append(
                    f"Tamper detected at event sequence {ev.sequence_number}: event hash mismatch"
                )

            expected_prev_hash = ev.event_hash

        is_intact = len(issues) == 0
        return CustodyChainVerificationResponse(
            evidence_id=evidence_id,
            evidence_reference=evidence.evidence_reference,
            is_chain_intact=is_intact,
            total_events=len(events),
            issues=issues,
            verified_at=now,
        )

    @classmethod
    async def verify_evidence_integrity(
        cls,
        db: AsyncSession,
        evidence_id: uuid.UUID,
        actor: User,
    ) -> EvidenceVerificationResultResponse:
        """Verifies physical storage bytes against the recorded ingestion SHA-256 fingerprint."""
        evidence = await db.get(EvidenceItem, evidence_id)
        if not evidence or evidence.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found")

        # Check authorization
        await cls._check_access(db, evidence, actor)

        now = datetime.now(UTC)
        calculated_sha256: str | None = None
        integrity_status_val: IntegrityStatus
        message: str
        is_verified = False

        try:
            raw_bytes = evidence_storage.read_evidence(evidence.storage_path)
            calculated_sha256 = hashlib.sha256(raw_bytes).hexdigest()

            if calculated_sha256 == evidence.sha256_hash:
                integrity_status_val = IntegrityStatus.VERIFIED
                message = "Cryptographic integrity verified: byte-level consistency confirmed with ingestion digest."
                is_verified = True
                action = CustodyAction.VERIFICATION_COMPLETED
            else:
                integrity_status_val = IntegrityStatus.INTEGRITY_MISMATCH
                message = "CRITICAL: Byte digest does not match ingestion fingerprint! Storage alteration detected."
                action = CustodyAction.INTEGRITY_MISMATCH_DETECTED
        except EvidenceStorageError as e:
            integrity_status_val = IntegrityStatus.MISSING if "not found" in str(e).lower() else IntegrityStatus.ERROR
            message = f"Integrity check failed: {str(e)}"
            action = CustodyAction.INTEGRITY_MISMATCH_DETECTED

        evidence.integrity_status = integrity_status_val.value
        evidence.last_verified_at = now
        await db.flush()

        # Audit custody verification
        await cls.record_custody_event(
            db=db,
            evidence_id=evidence.id,
            actor=actor,
            action=action,
            reason="Cryptographic hash verification requested",
            details={
                "result": integrity_status_val.value,
                "ingestion_sha256": evidence.sha256_hash,
                "calculated_sha256": calculated_sha256,
            },
        )
        await db.commit()

        return EvidenceVerificationResultResponse(
            evidence_id=evidence.id,
            evidence_reference=evidence.evidence_reference,
            integrity_status=integrity_status_val,
            ingestion_sha256=evidence.sha256_hash,
            calculated_sha256=calculated_sha256,
            verification_time=now,
            message=message,
            is_verified=is_verified,
        )

    @classmethod
    async def create_evidence_batch(
        cls,
        db: AsyncSession,
        incident_id: uuid.UUID,
        user: User,
        validated_files: list[ValidatedEvidenceFile],
        category: EvidenceCategory = EvidenceCategory.OTHER,
        description: str | None = None,
        source_description: str | None = None,
        collection_method: str = "user_upload",
    ) -> list[EvidenceItem]:
        """Validates quotas, encrypts artifacts, stores on disk, and records custody events."""
        # 1. Verify incident report exists
        incident = await db.get(IncidentReport, incident_id)
        if not incident or incident.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident report not found")

        # 2. Check citizen ownership or analyst authorization
        is_analyst_or_admin = user.role in [UserRole.ANALYST.value, UserRole.ADMINISTRATOR.value]
        if not is_analyst_or_admin and incident.reporter_user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only attach evidence to your own incident reports.",
            )

        # 3. Check incident evidence quota
        count_query = sa.select(sa.func.count(EvidenceItem.id)).where(
            EvidenceItem.incident_id == incident_id,
            EvidenceItem.deleted_at.is_(None),
        )
        current_count = (await db.execute(count_query)).scalar() or 0
        if current_count + len(validated_files) > settings.EVIDENCE_MAX_PER_INCIDENT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Incident evidence limit exceeded. Maximum {settings.EVIDENCE_MAX_PER_INCIDENT} "
                    f"artifacts permitted per report (currently has {current_count})."
                ),
            )

        # 4. Check user total storage quota
        total_upload_bytes = sum(f.file_size_bytes for f in validated_files)
        user_storage_query = sa.select(sa.func.coalesce(sa.func.sum(EvidenceItem.file_size_bytes), 0)).where(
            EvidenceItem.uploader_id == user.id,
            EvidenceItem.deleted_at.is_(None),
        )
        current_user_bytes = (await db.execute(user_storage_query)).scalar() or 0
        if current_user_bytes + total_upload_bytes > settings.EVIDENCE_MAX_STORAGE_PER_USER_BYTES:
            max_mb = settings.EVIDENCE_MAX_STORAGE_PER_USER_BYTES / (1024 * 1024)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"User evidence storage quota exceeded. Maximum total storage permitted: {max_mb:.0f} MB.",
            )

        created_items: list[EvidenceItem] = []

        for vf in validated_files:
            # Generate unique collision-checked reference
            while True:
                ref = EvidenceReferenceGenerator.generate_reference()
                exists = await db.execute(
                    sa.select(EvidenceItem.id).where(EvidenceItem.evidence_reference == ref)
                )
                if not exists.scalar_one_or_none():
                    break

            # Save encrypted file to private local disk
            storage_path = evidence_storage.save_evidence(vf.raw_bytes, ref)

            item = EvidenceItem(
                evidence_reference=ref,
                incident_id=incident_id,
                uploader_id=user.id,
                uploader_role=user.role,
                original_filename=vf.original_filename,
                file_extension=vf.file_extension,
                detected_mime_type=vf.detected_mime_type,
                file_size_bytes=vf.file_size_bytes,
                storage_path=storage_path,
                sha256_hash=vf.sha256_hash,
                is_encrypted=True,
                encryption_algorithm="AES-256-GCM",
                evidence_category=category.value,
                description=description,
                source_description=source_description,
                collection_method=collection_method,
                status=EvidenceStatus.PRESERVED.value,
                integrity_status=IntegrityStatus.UNVERIFIED.value,
                redaction_state="original",
            )
            db.add(item)
            await db.flush()

            # Record initial chain of custody events
            await cls.record_custody_event(
                db=db,
                evidence_id=item.id,
                actor=user,
                action=CustodyAction.UPLOADED,
                reason="Initial evidence ingestion into secure vault",
                details={
                    "sha256_hash": vf.sha256_hash,
                    "file_size_bytes": vf.file_size_bytes,
                    "mime_type": vf.detected_mime_type,
                    "sanitized_filename": vf.sanitized_filename,
                },
            )

            await cls.record_custody_event(
                db=db,
                evidence_id=item.id,
                actor=user,
                action=CustodyAction.ATTACHED_TO_INCIDENT,
                reason=f"Attached evidence to incident report {incident.report_reference}",
                details={"incident_id": str(incident.id), "incident_reference": incident.report_reference},
            )

            created_items.append(item)

        await db.commit()
        for itm in created_items:
            await db.refresh(itm)

        # Synchronize evidence items into ThreatGraph
        try:
            from app.services.graph_sync import GraphSyncService

            for itm in created_items:
                await GraphSyncService.sync_evidence_item(db, itm)
            await db.commit()
        except Exception:
            pass

        return created_items

    @classmethod
    async def _check_access(cls, db: AsyncSession, evidence: EvidenceItem, user: User) -> None:
        """Verifies citizen ownership or analyst/admin authorization."""
        if user.role in [UserRole.ANALYST.value, UserRole.ADMINISTRATOR.value]:
            return

        # Citizen can only view evidence for reports they filed
        incident = await db.get(IncidentReport, evidence.incident_id)
        if not incident or incident.reporter_user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this evidence record.",
            )

    @classmethod
    async def get_incident_evidence(
        cls,
        db: AsyncSession,
        incident_id: uuid.UUID,
        user: User,
    ) -> list[EvidenceItem]:
        """Fetches all active evidence records for an incident report."""
        incident = await db.get(IncidentReport, incident_id)
        if not incident or incident.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident report not found")

        is_analyst_or_admin = user.role in [UserRole.ANALYST.value, UserRole.ADMINISTRATOR.value]
        if not is_analyst_or_admin and incident.reporter_user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view evidence for this report.",
            )

        query = (
            sa.select(EvidenceItem)
            .where(
                EvidenceItem.incident_id == incident_id,
                EvidenceItem.deleted_at.is_(None),
            )
            .order_by(EvidenceItem.created_at.desc())
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    @classmethod
    async def get_evidence_detail(
        cls,
        db: AsyncSession,
        evidence_id: uuid.UUID,
        user: User,
    ) -> EvidenceItem:
        """Retrieves an evidence item with full custody history."""
        query = (
            sa.select(EvidenceItem)
            .options(
                selectinload(EvidenceItem.custody_events),
                selectinload(EvidenceItem.incident),
            )
            .where(
                EvidenceItem.id == evidence_id,
                EvidenceItem.deleted_at.is_(None),
            )
        )
        result = await db.execute(query)
        evidence = result.scalar_one_or_none()
        if not evidence:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found")

        await cls._check_access(db, evidence, user)
        return evidence

    @classmethod
    async def preview_evidence(
        cls,
        db: AsyncSession,
        evidence_id: uuid.UUID,
        user: User,
    ) -> tuple[bytes, str, str]:
        """Decrypts and returns evidence content for safe in-browser preview."""
        evidence = await db.get(EvidenceItem, evidence_id)
        if not evidence or evidence.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found")

        await cls._check_access(db, evidence, user)

        raw_bytes = evidence_storage.read_evidence(evidence.storage_path)

        # Audit preview request in custody log
        await cls.record_custody_event(
            db=db,
            evidence_id=evidence.id,
            actor=user,
            action=CustodyAction.PREVIEW_REQUESTED,
            reason="User requested secure in-browser preview",
        )
        await db.commit()

        return raw_bytes, evidence.detected_mime_type, evidence.original_filename

    @classmethod
    async def download_evidence(
        cls,
        db: AsyncSession,
        evidence_id: uuid.UUID,
        user: User,
    ) -> tuple[bytes, str, str]:
        """Decrypts and delivers evidence content for controlled download."""
        evidence = await db.get(EvidenceItem, evidence_id)
        if not evidence or evidence.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found")

        await cls._check_access(db, evidence, user)

        raw_bytes = evidence_storage.read_evidence(evidence.storage_path)

        # Audit download in custody log
        await cls.record_custody_event(
            db=db,
            evidence_id=evidence.id,
            actor=user,
            action=CustodyAction.DOWNLOADED,
            reason="User initiated controlled evidence download",
        )
        await db.commit()

        return raw_bytes, evidence.detected_mime_type, evidence.original_filename

    @classmethod
    async def request_deletion(
        cls,
        db: AsyncSession,
        evidence_id: uuid.UUID,
        user: User,
        reason: str,
    ) -> EvidenceItem:
        """Citizen requests deletion of an evidence item they submitted."""
        evidence = await db.get(EvidenceItem, evidence_id)
        if not evidence or evidence.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found")

        if evidence.uploader_id != user.id and user.role not in [
            UserRole.ANALYST.value,
            UserRole.ADMINISTRATOR.value,
        ]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only request deletion of your own evidence items.",
            )

        now = datetime.now(UTC)
        evidence.deletion_requested = True
        evidence.deletion_request_reason = reason
        evidence.deletion_requested_at = now
        evidence.status = EvidenceStatus.DELETION_REQUESTED.value

        await cls.record_custody_event(
            db=db,
            evidence_id=evidence.id,
            actor=user,
            action=CustodyAction.DELETION_REQUESTED,
            reason=reason,
        )
        await db.commit()
        await db.refresh(evidence)
        return evidence

    @classmethod
    async def update_metadata(
        cls,
        db: AsyncSession,
        evidence_id: uuid.UUID,
        user: User,
        category: EvidenceCategory | None,
        description: str | None,
        source_description: str | None,
        reason: str,
    ) -> EvidenceItem:
        """Updates evidence metadata with auditable custody tracking."""
        evidence = await db.get(EvidenceItem, evidence_id)
        if not evidence or evidence.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found")

        is_analyst_or_admin = user.role in [UserRole.ANALYST.value, UserRole.ADMINISTRATOR.value]
        if not is_analyst_or_admin and evidence.uploader_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot update metadata for another user's evidence.",
            )

        changes: dict[str, Any] = {}
        if category is not None and category.value != evidence.evidence_category:
            changes["category"] = {"from": evidence.evidence_category, "to": category.value}
            evidence.evidence_category = category.value

        if description is not None and description != evidence.description:
            changes["description"] = {"from": evidence.description, "to": description}
            evidence.description = description

        if source_description is not None and source_description != evidence.source_description:
            changes["source_description"] = {"from": evidence.source_description, "to": source_description}
            evidence.source_description = source_description

        if changes:
            await cls.record_custody_event(
                db=db,
                evidence_id=evidence.id,
                actor=user,
                action=CustodyAction.METADATA_UPDATED,
                reason=reason,
                details={"modifications": changes},
            )
            await db.commit()
            await db.refresh(evidence)

        return evidence

    @classmethod
    async def flag_evidence(
        cls,
        db: AsyncSession,
        evidence_id: uuid.UUID,
        user: User,
        reason: str,
    ) -> EvidenceItem:
        """Analyst flags an evidence artifact for special investigation."""
        evidence = await db.get(EvidenceItem, evidence_id)
        if not evidence or evidence.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found")

        evidence.flagged = True
        evidence.flag_reason = reason
        evidence.status = EvidenceStatus.FLAGGED.value

        await cls.record_custody_event(
            db=db,
            evidence_id=evidence.id,
            actor=user,
            action=CustodyAction.FLAGGED,
            reason=reason,
        )
        await db.commit()
        await db.refresh(evidence)
        return evidence

    @classmethod
    async def unflag_evidence(
        cls,
        db: AsyncSession,
        evidence_id: uuid.UUID,
        user: User,
        reason: str,
    ) -> EvidenceItem:
        """Analyst removes flag from an evidence artifact."""
        evidence = await db.get(EvidenceItem, evidence_id)
        if not evidence or evidence.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found")

        evidence.flagged = False
        evidence.flag_reason = None
        evidence.status = EvidenceStatus.AVAILABLE.value

        await cls.record_custody_event(
            db=db,
            evidence_id=evidence.id,
            actor=user,
            action=CustodyAction.UNFLAGGED,
            reason=reason,
        )
        await db.commit()
        await db.refresh(evidence)
        return evidence

    @classmethod
    async def execute_deletion(
        cls,
        db: AsyncSession,
        evidence_id: uuid.UUID,
        user: User,
        reason: str,
    ) -> EvidenceItem:
        """Executes evidence deletion: physically scrubs storage file and preserves custody ledger."""
        evidence = await db.get(EvidenceItem, evidence_id)
        if not evidence or evidence.deleted_at is not None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence item not found")

        # Physically remove encrypted file from disk
        evidence_storage.delete_evidence(evidence.storage_path)

        now = datetime.now(UTC)
        evidence.status = EvidenceStatus.DELETED.value
        evidence.deleted_at = now

        # Append final terminal custody event
        await cls.record_custody_event(
            db=db,
            evidence_id=evidence.id,
            actor=user,
            action=CustodyAction.DELETED,
            reason=reason,
            details={"storage_path_deleted": evidence.storage_path},
        )
        await db.commit()
        await db.refresh(evidence)
        return evidence

    @classmethod
    async def get_analyst_evidence_inventory(
        cls,
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        category: str | None = None,
        status_filter: str | None = None,
        integrity_status: str | None = None,
        search: str | None = None,
    ) -> tuple[list[EvidenceItem], int]:
        """Provides filtered, paginated inventory of evidence artifacts for analyst investigations."""
        base_query = sa.select(EvidenceItem).where(EvidenceItem.deleted_at.is_(None))

        if category:
            base_query = base_query.where(EvidenceItem.evidence_category == category)
        if status_filter:
            base_query = base_query.where(EvidenceItem.status == status_filter)
        if integrity_status:
            base_query = base_query.where(EvidenceItem.integrity_status == integrity_status)
        if search:
            search_pattern = f"%{search.strip()}%"
            base_query = base_query.where(
                sa.or_(
                    EvidenceItem.evidence_reference.ilike(search_pattern),
                    EvidenceItem.original_filename.ilike(search_pattern),
                    EvidenceItem.description.ilike(search_pattern),
                    EvidenceItem.sha256_hash.ilike(search_pattern),
                )
            )

        # Count total
        count_query = sa.select(sa.func.count()).select_from(base_query.subquery())
        total = (await db.execute(count_query)).scalar() or 0

        # Paginate
        offset = (page - 1) * page_size
        paginated_query = base_query.order_by(EvidenceItem.created_at.desc()).offset(offset).limit(page_size)
        result = await db.execute(paginated_query)
        items = list(result.scalars().all())

        return items, total
