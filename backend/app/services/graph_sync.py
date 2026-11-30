"""Graph Synchronization, Provenance Ingestion, and Backfill Reconciliation Service for ThreatGraph."""

import re
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import (
    EntityType,
    GraphRelationshipType,
    ObservationSourceType,
    RelationshipOrigin,
)
from app.models.evidence import EvidenceItem
from app.models.incident import IncidentReport
from app.models.scan import Scan
from app.models.threatgraph import GraphEntity
from app.services.entity_normalization import EntityNormalizer
from app.services.graph_service import GraphService

# Safe heuristic patterns for UPI in incident text
RE_UPI_PATTERN = re.compile(r"\b[a-zA-Z0-9.\-_]{2,64}@[a-zA-Z]{2,32}\b")


class GraphSyncService:
    """Synchronizes Phase 3 Scans, Phase 4 Reports, and Phase 5 Evidence into ThreatGraph."""

    @classmethod
    async def sync_incident_report(
        cls,
        db: AsyncSession,
        incident: IncidentReport,
    ) -> list[GraphEntity]:
        """Idempotently ingests an incident report, its indicators, and structural relationships into ThreatGraph."""
        synced_entities: list[GraphEntity] = []

        # 1. Ensure the Incident Report itself is represented as a canonical INCIDENT node
        incident_entity = await GraphService.get_or_create_entity(
            db=db,
            entity_type=EntityType.INCIDENT,
            raw_value=incident.report_reference,
            context={"category": incident.category, "channel": incident.channel},
            source_time=incident.submitted_at,
        )
        if incident_entity:
            synced_entities.append(incident_entity)

        # 2. Ingest structured indicators extracted during Phase 4 intake
        # Query indicators with report
        stmt = sa.select(IncidentReport).options(selectinload(IncidentReport.indicators)).where(IncidentReport.id == incident.id)
        res = await db.execute(stmt)
        full_incident = res.scalar_one_or_none() or incident

        indicator_entities: list[GraphEntity] = []

        for ind in full_incident.indicators:
            # Map indicator_type string to EntityType
            mapped_type = cls._map_indicator_type(ind.indicator_type)
            if not mapped_type:
                continue

            entity = await GraphService.get_or_create_entity(
                db=db,
                entity_type=mapped_type,
                raw_value=ind.raw_value,
                context={"source_field": ind.source_field},
                source_time=ind.created_at or incident.submitted_at,
            )
            if not entity:
                continue

            indicator_entities.append(entity)
            if entity not in synced_entities:
                synced_entities.append(entity)

            # Record auditable observation
            obs = await GraphService.record_observation(
                db=db,
                entity=entity,
                source_type=ObservationSourceType.INCIDENT_REPORT,
                source_record_id=incident.report_reference,
                source_field=ind.source_field,
                extracted_context=ind.context_snippet,
                extraction_method="phase4_incident_intake",
                extraction_confidence=ind.confidence or "medium",
                confidence_explanation=f"Extracted from incident report field '{ind.source_field}'",
                report_id=incident.id,
                observation_time=ind.created_at or incident.submitted_at,
            )

            # Edge 1: Incident Node -> OBSERVED_IN_REPORT -> Indicator Entity
            if incident_entity and incident_entity.id != entity.id:
                explanation = (
                    f"Observable {entity.safe_display_value} was observed in report {incident.report_reference} "
                    f"via field '{ind.source_field}'."
                )
                await GraphService.create_or_update_relationship(
                    db=db,
                    source_entity=incident_entity,
                    target_entity=entity,
                    relationship_type=GraphRelationshipType.OBSERVED_IN_REPORT,
                    confidence=ind.confidence or "medium",
                    confidence_explanation=explanation,
                    relationship_origin=RelationshipOrigin.DIRECT_OBSERVATION.value,
                    source_observation_id=str(obs.id),
                    report_id=incident.report_reference,
                    observation_time=incident.submitted_at,
                )

            # Edge 2: If Entity is URL, extract domain and link URL -> USES_DOMAIN -> Domain
            if entity.entity_type == EntityType.URL.value:
                domain_norm = EntityNormalizer.normalize_domain(entity.canonical_value)
                if domain_norm:
                    domain_entity = await GraphService.get_or_create_entity(
                        db=db,
                        entity_type=EntityType.DOMAIN,
                        raw_value=domain_norm.canonical_value,
                        source_time=incident.submitted_at,
                    )
                    if domain_entity and domain_entity.id != entity.id:
                        if domain_entity not in synced_entities:
                            synced_entities.append(domain_entity)
                        await GraphService.create_or_update_relationship(
                            db=db,
                            source_entity=entity,
                            target_entity=domain_entity,
                            relationship_type=GraphRelationshipType.USES_DOMAIN,
                            confidence="high",
                            confidence_explanation=f"URL {entity.safe_display_value} resides on domain {domain_entity.safe_display_value}.",
                            relationship_origin=RelationshipOrigin.DETERMINISTIC_EXTRACTION.value,
                            report_id=incident.report_reference,
                            observation_time=incident.submitted_at,
                        )

        # 3. Check for Impersonated Brand / Organization in affected_service
        if incident.affected_service and incident.affected_service.strip():
            brand_entity = await GraphService.get_or_create_entity(
                db=db,
                entity_type=EntityType.ORGANIZATION_BRAND,
                raw_value=incident.affected_service,
                source_time=incident.submitted_at,
            )
            if brand_entity and incident_entity and brand_entity.id != incident_entity.id:
                synced_entities.append(brand_entity)
                await GraphService.create_or_update_relationship(
                    db=db,
                    source_entity=incident_entity,
                    target_entity=brand_entity,
                    relationship_type=GraphRelationshipType.IMPERSONATES_BRAND,
                    confidence="medium",
                    confidence_explanation=f"Report {incident.report_reference} asserts impersonation of {brand_entity.safe_display_value}.",
                    relationship_origin=RelationshipOrigin.DIRECT_OBSERVATION.value,
                    report_id=incident.report_reference,
                    observation_time=incident.submitted_at,
                )

        # 4. Check for UPI IDs mentioned in description or message content
        content_to_check = f"{incident.description or ''} {incident.message_content or ''}"
        for upi_match in RE_UPI_PATTERN.findall(content_to_check):
            upi_norm = EntityNormalizer.normalize_upi(upi_match)
            if upi_norm:
                upi_entity = await GraphService.get_or_create_entity(
                    db=db,
                    entity_type=EntityType.UPI_ID,
                    raw_value=upi_norm.canonical_value,
                    source_time=incident.submitted_at,
                )
                if upi_entity and incident_entity and upi_entity.id != incident_entity.id:
                    synced_entities.append(upi_entity)
                    await GraphService.create_or_update_relationship(
                        db=db,
                        source_entity=incident_entity,
                        target_entity=upi_entity,
                        relationship_type=GraphRelationshipType.SHARES_IDENTIFIER,
                        confidence="medium",
                        confidence_explanation=f"Payment identifier {upi_entity.safe_display_value} cited in report {incident.report_reference}.",
                        relationship_origin=RelationshipOrigin.DIRECT_OBSERVATION.value,
                        report_id=incident.report_reference,
                        observation_time=incident.submitted_at,
                    )

        # 5. Connect pairwise co-occurring observables in this report (up to a reasonable limit)
        for i in range(len(indicator_entities)):
            for j in range(i + 1, min(len(indicator_entities), i + 4)):
                ent_a = indicator_entities[i]
                ent_b = indicator_entities[j]
                if ent_a.id != ent_b.id:
                    co_explanation = (
                        f"Observables {ent_a.safe_display_value} and {ent_b.safe_display_value} "
                        f"co-occurred within incident report {incident.report_reference}."
                    )
                    await GraphService.create_or_update_relationship(
                        db=db,
                        source_entity=ent_a,
                        target_entity=ent_b,
                        relationship_type=GraphRelationshipType.CO_OCCURS_IN_REPORT,
                        confidence="medium",
                        confidence_explanation=co_explanation,
                        relationship_origin=RelationshipOrigin.SHARED_INCIDENT.value,
                        report_id=incident.report_reference,
                        observation_time=incident.submitted_at,
                    )

        await db.flush()
        return synced_entities

    @classmethod
    async def sync_scanner_result(
        cls,
        db: AsyncSession,
        scan: Scan,
    ) -> list[GraphEntity]:
        """Ingests indicators from threat scanner executions into ThreatGraph."""
        synced_entities: list[GraphEntity] = []

        stmt = sa.select(Scan).options(selectinload(Scan.indicators)).where(Scan.id == scan.id)
        res = await db.execute(stmt)
        full_scan = res.scalar_one_or_none() or scan

        for ind in full_scan.indicators:
            mapped_type = cls._map_indicator_type(ind.indicator_type)
            if not mapped_type:
                continue

            entity = await GraphService.get_or_create_entity(
                db=db,
                entity_type=mapped_type,
                raw_value=ind.raw_value,
                source_time=scan.created_at,
            )
            if not entity:
                continue

            synced_entities.append(entity)

            # Record observation
            await GraphService.record_observation(
                db=db,
                entity=entity,
                source_type=ObservationSourceType.SCANNER_RESULT,
                source_record_id=str(scan.id),
                source_field="scanner_input",
                extracted_context=f"Scanner verdict: {scan.verdict}, risk score: {scan.risk_score}",
                extraction_method="phase3_threat_scanner",
                extraction_confidence=scan.confidence or "medium",
                confidence_explanation=f"Threat scanner observation with risk verdict '{scan.verdict}'",
                scan_id=scan.id,
                observation_time=scan.created_at,
            )

        await db.flush()
        return synced_entities

    @classmethod
    async def sync_evidence_item(
        cls,
        db: AsyncSession,
        evidence: EvidenceItem,
    ) -> list[GraphEntity]:
        """Connects evidence metadata to the corresponding incident in ThreatGraph."""
        synced: list[GraphEntity] = []

        # Find incident report
        stmt = sa.select(IncidentReport).where(IncidentReport.id == evidence.incident_id)
        inc_res = await db.execute(stmt)
        incident = inc_res.scalar_one_or_none()
        if not incident:
            return synced

        # Ensure Incident node exists
        incident_entity = await GraphService.get_or_create_entity(
            db=db,
            entity_type=EntityType.INCIDENT,
            raw_value=incident.report_reference,
            source_time=evidence.created_at,
        )
        if incident_entity:
            synced.append(incident_entity)
            # Record observation on the incident entity
            await GraphService.record_observation(
                db=db,
                entity=incident_entity,
                source_type=ObservationSourceType.EVIDENCE_METADATA,
                source_record_id=evidence.evidence_reference,
                source_field="evidence_file",
                extracted_context=f"Evidence {evidence.evidence_reference} ({evidence.evidence_category}) preserved with SHA-256 {evidence.sha256_hash[:16]}...",
                extraction_method="phase5_evidence_vault",
                extraction_confidence="high",
                confidence_explanation=f"Forensic artifact {evidence.original_filename} verified in evidence vault.",
                evidence_id=evidence.id,
                report_id=incident.id,
                observation_time=evidence.created_at,
            )

        await db.flush()
        return synced

    @classmethod
    async def reconcile_all(cls, db: AsyncSession) -> dict[str, Any]:
        """Comprehensive backfill service synchronizing all past reports, scans, and evidence items."""
        start_time = datetime.now(UTC)

        # 1. Backfill Incident Reports
        inc_stmt = sa.select(IncidentReport).order_by(IncidentReport.submitted_at.asc())
        incidents = (await db.execute(inc_stmt)).scalars().all()
        synced_reports = 0
        for inc in incidents:
            await cls.sync_incident_report(db, inc)
            synced_reports += 1

        # 2. Backfill Scans
        scan_stmt = sa.select(Scan).order_by(Scan.created_at.asc())
        scans = (await db.execute(scan_stmt)).scalars().all()
        synced_scans = 0
        for s in scans:
            await cls.sync_scanner_result(db, s)
            synced_scans += 1

        # 3. Backfill Evidence
        ev_stmt = sa.select(EvidenceItem).order_by(EvidenceItem.created_at.asc())
        evidence_items = (await db.execute(ev_stmt)).scalars().all()
        synced_evidence = 0
        for ev in evidence_items:
            await cls.sync_evidence_item(db, ev)
            synced_evidence += 1

        await db.commit()

        # Count total entities now in graph
        tot_stmt = sa.select(sa.func.count(GraphEntity.id))
        total_entities = (await db.execute(tot_stmt)).scalar() or 0

        duration_sec = (datetime.now(UTC) - start_time).total_seconds()

        return {
            "status": "reconciliation_complete",
            "reports_synced": synced_reports,
            "scans_synced": synced_scans,
            "evidence_synced": synced_evidence,
            "total_graph_entities": total_entities,
            "duration_seconds": round(duration_sec, 3),
            "timestamp": datetime.now(UTC).isoformat(),
        }

    @classmethod
    def _map_indicator_type(cls, raw_type: str) -> EntityType | None:
        """Translates raw indicator types to ThreatGraph EntityType."""
        clean = raw_type.lower()
        if clean in ("domain", "fqdn", "hostname"):
            return EntityType.DOMAIN
        elif clean in ("ipv4", "ip"):
            return EntityType.IPV4
        elif clean == "ipv6":
            return EntityType.IPV6
        elif clean in ("url", "uri"):
            return EntityType.URL
        elif clean in ("email", "mail"):
            return EntityType.EMAIL
        elif clean in ("phone", "mobile", "telephone"):
            return EntityType.PHONE
        elif clean in ("upi", "upi_id", "vpa"):
            return EntityType.UPI_ID
        elif clean in ("crypto", "crypto_address", "btc", "eth"):
            return EntityType.CRYPTO_ADDRESS
        return None
