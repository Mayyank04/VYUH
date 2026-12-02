"""External Threat Intelligence Orchestration, Cache, Provenance & Review Service (VYUH Phase 9)."""

import asyncio
import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.intelligence.base import NormalizedIntelResult, ProviderLookupError
from app.intelligence.privacy import IndicatorPrivacyValidator, PrivacyValidationResult
from app.intelligence.registry import provider_registry
from app.models.enums import (
    IntelIndicatorType,
    IntelProviderStatus,
    IntelReviewAction,
    IntelVerdict,
    ObservationSourceType,
)
from app.models.intelligence import (
    IntelligenceCacheEntry,
    IntelligenceLookup,
    IntelligenceProviderSetting,
    IntelligenceResult,
)
from app.models.threatgraph import EntityObservation, GraphEntity
from app.models.user import User
from app.services.audit_service import record_audit_event

CACHE_VERSION = "v1"


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def _hash_indicator(indicator_type: str, canonical_indicator: str) -> str:
    raw = f"{indicator_type}:{canonical_indicator}".encode()
    return hashlib.sha256(raw).hexdigest()


def _generate_lookup_ref() -> str:
    year = datetime.now(UTC).year
    suffix = uuid.uuid4().hex[:6].upper()
    return f"VYUH-INT-{year}-{suffix}"


class IntelligenceService:
    """Coordinates privacy validation, consent, local cache, provider adapters, and analyst review."""

    @staticmethod
    async def list_provider_statuses(db: AsyncSession) -> list[dict[str, Any]]:
        """Returns operational status and configuration metadata for all registered providers (no secrets)."""
        rows = (await db.execute(sa.select(IntelligenceProviderSetting))).scalars().all()
        db_map = {r.provider_id: r for r in rows}

        statuses: list[dict[str, Any]] = []
        for adapter in provider_registry.list_providers():
            meta = adapter.metadata
            db_row = db_map.get(meta.provider_id)
            is_enabled = db_row.is_enabled if db_row else False
            configured = adapter.is_configured()
            op_status = adapter.get_status(
                globally_enabled=settings.EXTERNAL_INTEL_ENABLED,
                provider_enabled=is_enabled,
            )
            statuses.append({
                "provider_id": meta.provider_id,
                "provider_name": meta.provider_name,
                "api_version": meta.api_version,
                "official_docs_url": meta.official_docs_url,
                "supported_indicator_types": [t.value for t in meta.supported_indicator_types],
                "requires_api_key": meta.requires_api_key,
                "is_configured": configured,
                "globally_enabled": settings.EXTERNAL_INTEL_ENABLED,
                "is_enabled": is_enabled,
                "status": op_status.value,
                "free_tier_summary": meta.free_tier_summary,
                "rate_limit_summary": meta.rate_limit_summary,
                "cache_ttl_seconds": meta.cache_ttl_seconds,
                "privacy_disclosure": meta.privacy_disclosure,
                "attribution_notice": meta.attribution_notice,
                "limitations_notice": meta.limitations_notice,
                "last_status": db_row.last_status if db_row else op_status.value,
                "last_error": db_row.last_error if db_row else None,
                "last_success_at": db_row.last_success_at if db_row else None,
            })
        return statuses

    @staticmethod
    async def set_provider_enabled(
        db: AsyncSession,
        provider_id: str,
        enabled: bool,
        analyst: User,
    ) -> dict[str, Any]:
        """Toggles a provider locally; rejects enabling an unconfigured provider."""
        adapter = provider_registry.get(provider_id)
        if not adapter:
            raise ValueError(f"Unknown provider '{provider_id}'.")
        if enabled and not adapter.is_configured():
            raise ValueError(
                f"Cannot enable '{adapter.metadata.provider_name}': API key is not configured in backend environment."
            )

        row = (
            await db.execute(
                sa.select(IntelligenceProviderSetting).where(
                    IntelligenceProviderSetting.provider_id == provider_id
                )
            )
        ).scalar_one_or_none()
        now = datetime.now(UTC)
        new_status = (
            IntelProviderStatus.CONFIGURED.value if enabled else IntelProviderStatus.DISABLED.value
        )
        if row is None:
            row = IntelligenceProviderSetting(
                provider_id=provider_id,
                is_enabled=enabled,
                last_status=new_status,
                updated_by_id=analyst.id,
                updated_at=now,
            )
            db.add(row)
        else:
            row.is_enabled = enabled
            row.last_status = new_status
            row.updated_by_id = analyst.id
            row.updated_at = now

        await record_audit_event(
            db=db,
            event_type="external_intel_provider_toggled",
            outcome="success",
            actor_id=analyst.id,
            target_id=provider_id,
            details={"is_enabled": enabled},
        )
        await db.flush()
        all_statuses = await IntelligenceService.list_provider_statuses(db)
        return next(s for s in all_statuses if s["provider_id"] == provider_id)

    @staticmethod
    def preview_privacy(indicator_type: IntelIndicatorType, raw_value: str) -> PrivacyValidationResult:
        """Runs non-transmitting privacy validation & safe URL transformation preview."""
        return IndicatorPrivacyValidator.validate(indicator_type, raw_value)

    @classmethod
    async def execute_lookup(
        cls,
        *,
        db: AsyncSession,
        analyst: User,
        indicator_type: IntelIndicatorType,
        raw_value: str,
        provider_ids: list[str],
        consent_confirmed: bool,
        confirmed_sanitized_indicator: str | None = None,
        incident_id: uuid.UUID | None = None,
        entity_id: uuid.UUID | None = None,
        campaign_id: uuid.UUID | None = None,
        bypass_cache: bool = False,
    ) -> IntelligenceLookup:
        """Executes an explicit, consented external intelligence lookup with strict privacy controls."""
        # 1. Server-side consent enforcement
        if not consent_confirmed:
            raise ValueError("Explicit analyst privacy consent is required before any external lookup.")

        # 2. Privacy validation
        validation = IndicatorPrivacyValidator.validate(indicator_type, raw_value)
        if not validation.is_allowed:
            raise ValueError(validation.rejection_reason or "Indicator blocked by privacy policy.")

        if validation.was_transformed and confirmed_sanitized_indicator != validation.sanitized_indicator:
            raise ValueError(
                "Indicator was sanitized to remove sensitive parameters/credentials. "
                "Analyst must explicitly confirm the sanitized indicator before transmission."
            )

        if not provider_ids:
            raise ValueError("At least one provider must be selected.")

        # 3. Verify global & per-provider enablement
        if not settings.EXTERNAL_INTEL_ENABLED:
            raise ValueError(
                "External intelligence lookups are globally disabled (EXTERNAL_INTEL_ENABLED=false)."
            )

        settings_rows = (await db.execute(sa.select(IntelligenceProviderSetting))).scalars().all()
        enabled_map = {r.provider_id: r.is_enabled for r in settings_rows}
        settings_map = {r.provider_id: r for r in settings_rows}

        selected_adapters = []
        for pid in dict.fromkeys(provider_ids):
            adapter = provider_registry.get(pid)
            if not adapter:
                raise ValueError(f"Unknown provider '{pid}'.")
            if not adapter.is_configured():
                raise ValueError(f"Provider '{pid}' is not configured (missing API key).")
            if not enabled_map.get(pid, False):
                raise ValueError(f"Provider '{pid}' is currently disabled in intelligence settings.")
            if not adapter.supports_indicator(indicator_type):
                raise ValueError(
                    f"Provider '{pid}' does not support indicator type '{indicator_type.value}'."
                )
            selected_adapters.append(adapter)

        now = datetime.now(UTC)
        canon = validation.sanitized_indicator
        defanged = validation.sanitized_defanged
        ind_hash = _hash_indicator(indicator_type.value, canon)

        # 4. Create parent lookup record
        lookup = IntelligenceLookup(
            lookup_reference=_generate_lookup_ref(),
            analyst_id=analyst.id,
            indicator_type=indicator_type.value,
            canonical_indicator=canon,
            defanged_indicator=defanged,
            was_sanitized=validation.was_transformed,
            sanitization_notes=validation.transformation_notes,
            privacy_mode="selective_provider" if len(selected_adapters) == 1 else "manual_lookup",
            consent_confirmed=True,
            consent_timestamp=now,
            incident_id=incident_id,
            entity_id=entity_id,
            campaign_id=campaign_id,
        )
        db.add(lookup)
        await db.flush()

        # 5. Check local cache & run live adapters for misses
        cache_hits: dict[str, IntelligenceCacheEntry] = {}
        adapters_to_query = []

        if not bypass_cache:
            cache_stmt = sa.select(IntelligenceCacheEntry).where(
                IntelligenceCacheEntry.provider_id.in_([a.metadata.provider_id for a in selected_adapters]),
                IntelligenceCacheEntry.indicator_type == indicator_type.value,
                IntelligenceCacheEntry.indicator_hash == ind_hash,
            )
            for c_entry in (await db.execute(cache_stmt)).scalars().all():
                exp = _ensure_utc(c_entry.expires_at)
                if exp and exp > now:
                    cache_hits[c_entry.provider_id] = c_entry

        for adapter in selected_adapters:
            if adapter.metadata.provider_id not in cache_hits:
                adapters_to_query.append(adapter)

        live_outcomes: dict[str, NormalizedIntelResult | Exception] = {}
        if adapters_to_query:
            tasks = [
                adapter.lookup(indicator_type, canon, defanged) for adapter in adapters_to_query
            ]
            raw_results = await asyncio.gather(*tasks, return_exceptions=True)
            for adapter, res in zip(adapters_to_query, raw_results, strict=True):
                live_outcomes[adapter.metadata.provider_id] = res

        # 6. Persist IntelligenceResult rows & update cache / provider telemetry
        verdicts_observed: list[str] = []
        result_rows: list[IntelligenceResult] = []

        for adapter in selected_adapters:
            pid = adapter.metadata.provider_id
            meta = adapter.metadata

            if pid in cache_hits:
                c_entry = cache_hits[pid]
                p = c_entry.normalized_payload
                res_row = IntelligenceResult(
                    lookup_id=lookup.id,
                    provider_id=pid,
                    provider_name=meta.provider_name,
                    provider_version=meta.api_version,
                    verdict=p["verdict"],
                    provider_verdict_raw=p["provider_verdict_raw"],
                    confidence=float(p["confidence"]),
                    threat_categories=p.get("threat_categories", []),
                    tags=p.get("tags", []),
                    source_reference=p.get("source_reference"),
                    source_url=p.get("source_url"),
                    report_count=p.get("report_count"),
                    cache_hit=True,
                    data_freshness="cached",
                    expires_at=_ensure_utc(c_entry.expires_at),
                    result_status="success",
                    attribution=meta.attribution_notice,
                    limitations=meta.limitations_notice,
                    raw_summary=p.get("raw_summary", {}),
                )
                verdicts_observed.append(p["verdict"])
                db.add(res_row)
                result_rows.append(res_row)
                continue

            outcome = live_outcomes.get(pid)
            p_setting = settings_map.get(pid)

            if isinstance(outcome, Exception):
                err_code = outcome.code if isinstance(outcome, ProviderLookupError) else "provider_error"
                err_msg = outcome.message if isinstance(outcome, ProviderLookupError) else "External lookup failed."
                if p_setting:
                    p_setting.last_status = err_code
                    p_setting.last_error = err_msg[:250]
                    p_setting.updated_at = now
                res_row = IntelligenceResult(
                    lookup_id=lookup.id,
                    provider_id=pid,
                    provider_name=meta.provider_name,
                    provider_version=meta.api_version,
                    verdict=IntelVerdict.UNAVAILABLE.value,
                    provider_verdict_raw=err_code,
                    confidence=0.0,
                    cache_hit=False,
                    data_freshness="unavailable",
                    result_status="error",
                    error_message=err_msg,
                    attribution=meta.attribution_notice,
                    limitations=meta.limitations_notice,
                )
                verdicts_observed.append(IntelVerdict.UNAVAILABLE.value)
                db.add(res_row)
                result_rows.append(res_row)
            elif isinstance(outcome, NormalizedIntelResult):
                expires_at = now + timedelta(seconds=outcome.ttl_seconds)
                if p_setting:
                    p_setting.last_status = IntelProviderStatus.CONFIGURED.value
                    p_setting.last_error = None
                    p_setting.last_success_at = now
                    p_setting.updated_at = now

                res_row = IntelligenceResult(
                    lookup_id=lookup.id,
                    provider_id=pid,
                    provider_name=outcome.provider_name,
                    provider_version=outcome.provider_version,
                    verdict=outcome.verdict.value,
                    provider_verdict_raw=outcome.provider_verdict_raw,
                    confidence=outcome.confidence,
                    threat_categories=outcome.threat_categories,
                    tags=outcome.tags,
                    source_reference=outcome.source_reference,
                    source_url=outcome.source_url,
                    first_seen_at=outcome.first_seen_at,
                    last_seen_at=outcome.last_seen_at,
                    report_count=outcome.report_count,
                    cache_hit=False,
                    data_freshness="live",
                    expires_at=expires_at,
                    result_status="success",
                    attribution=outcome.attribution,
                    limitations=outcome.limitations,
                    raw_summary=outcome.raw_summary,
                )
                verdicts_observed.append(outcome.verdict.value)
                db.add(res_row)
                result_rows.append(res_row)

                # Upsert local TTL cache
                cache_payload = {
                    "verdict": outcome.verdict.value,
                    "provider_verdict_raw": outcome.provider_verdict_raw,
                    "confidence": outcome.confidence,
                    "threat_categories": outcome.threat_categories,
                    "tags": outcome.tags,
                    "source_reference": outcome.source_reference,
                    "source_url": outcome.source_url,
                    "report_count": outcome.report_count,
                    "raw_summary": outcome.raw_summary,
                }
                existing_cache = (
                    await db.execute(
                        sa.select(IntelligenceCacheEntry).where(
                            IntelligenceCacheEntry.provider_id == pid,
                            IntelligenceCacheEntry.indicator_type == indicator_type.value,
                            IntelligenceCacheEntry.indicator_hash == ind_hash,
                        )
                    )
                ).scalar_one_or_none()
                if existing_cache:
                    existing_cache.normalized_payload = cache_payload
                    existing_cache.cached_at = now
                    existing_cache.expires_at = expires_at
                else:
                    db.add(
                        IntelligenceCacheEntry(
                            provider_id=pid,
                            indicator_type=indicator_type.value,
                            indicator_hash=ind_hash,
                            defanged_indicator=defanged,
                            cache_version=CACHE_VERSION,
                            normalized_payload=cache_payload,
                            cached_at=now,
                            expires_at=expires_at,
                        )
                    )

        # 7. Compute Summary Verdict & Provider Disagreement (never flatten disagreement!)
        summary_verdict, has_disagreement, disagreement_text = cls._summarize_disagreement(result_rows)
        lookup.summary_verdict = summary_verdict
        lookup.has_disagreement = has_disagreement
        lookup.disagreement_explanation = disagreement_text

        # 8. Optional ThreatGraph Provenance Observation (never auto-merges or overwrites entity)
        if entity_id is not None and summary_verdict in (
            IntelVerdict.MALICIOUS.value,
            IntelVerdict.SUSPICIOUS.value,
        ):
            ent = (
                await db.execute(sa.select(GraphEntity).where(GraphEntity.id == entity_id))
            ).scalar_one_or_none()
            if ent:
                db.add(
                    EntityObservation(
                        entity_id=ent.id,
                        source_type=ObservationSourceType.EXTERNAL_INTELLIGENCE.value,
                        source_record_id=lookup.lookup_reference,
                        source_field="external_intel_lookup",
                        extracted_context=f"External enrichment ({summary_verdict}) via {', '.join(r.provider_id for r in result_rows)}",
                        extraction_method="opt_in_external_enrichment",
                        extraction_confidence="medium" if has_disagreement else "high",
                    )
                )

        # 9. Audit Log
        await record_audit_event(
            db=db,
            event_type="external_intel_lookup_executed",
            outcome="success",
            actor_id=analyst.id,
            target_id=lookup.lookup_reference,
            details={
                "indicator_type": indicator_type.value,
                "defanged_indicator": defanged,
                "providers": [a.metadata.provider_id for a in selected_adapters],
                "summary_verdict": summary_verdict,
                "has_disagreement": has_disagreement,
            },
        )
        await db.flush()

        # Reload with results
        reloaded = (
            await db.execute(
                sa.select(IntelligenceLookup)
                .where(IntelligenceLookup.id == lookup.id)
                .options(selectinload(IntelligenceLookup.results))
            )
        ).scalar_one()
        return reloaded

    @staticmethod
    def _summarize_disagreement(results: list[IntelligenceResult]) -> tuple[str, bool, str | None]:
        """Preserves provider disagreement instead of flattening into majority-vote truth."""
        valid = [r for r in results if r.result_status == "success"]
        if not valid:
            return IntelVerdict.UNAVAILABLE.value, False, "All selected providers were unavailable or returned errors."

        verdicts = {r.verdict for r in valid}
        has_disagreement = len(verdicts) > 1
        disagreement_note = None
        if has_disagreement:
            breakdown = ", ".join(f"{r.provider_name}: {r.verdict}" for r in valid)
            disagreement_note = (
                f"Provider disagreement detected ({breakdown}). "
                "Conflicting verdicts may reflect differing coverage windows or feed specializations."
            )

        if IntelVerdict.MALICIOUS.value in verdicts:
            return IntelVerdict.MALICIOUS.value, has_disagreement, disagreement_note
        if IntelVerdict.SUSPICIOUS.value in verdicts:
            return IntelVerdict.SUSPICIOUS.value, has_disagreement, disagreement_note
        if IntelVerdict.BENIGN_OR_NO_THREAT_FOUND.value in verdicts:
            return IntelVerdict.BENIGN_OR_NO_THREAT_FOUND.value, has_disagreement, disagreement_note
        return IntelVerdict.UNKNOWN.value, has_disagreement, disagreement_note

    @staticmethod
    async def review_lookup(
        db: AsyncSession,
        lookup_id: uuid.UUID,
        action: IntelReviewAction,
        rationale: str,
        analyst: User,
    ) -> IntelligenceLookup:
        """Records a separate analyst review without mutating provider results."""
        if action in (
            IntelReviewAction.DISPUTE,
            IntelReviewAction.IRRELEVANT,
            IntelReviewAction.DISMISS,
        ) and len(rationale.strip()) < 10:
            raise ValueError("Consequential review actions require a rationale of at least 10 characters.")

        lookup = (
            await db.execute(
                sa.select(IntelligenceLookup)
                .where(IntelligenceLookup.id == lookup_id)
                .options(selectinload(IntelligenceLookup.results))
            )
        ).scalar_one_or_none()
        if not lookup:
            raise ValueError("Intelligence lookup not found.")

        lookup.review_action = action.value
        lookup.review_rationale = rationale.strip()
        lookup.reviewed_by_id = analyst.id
        lookup.reviewed_at = datetime.now(UTC)

        await record_audit_event(
            db=db,
            event_type="external_intel_lookup_reviewed",
            outcome="success",
            actor_id=analyst.id,
            target_id=lookup.lookup_reference,
            details={"action": action.value, "rationale": rationale.strip()},
        )
        await db.flush()
        return lookup

    @staticmethod
    async def invalidate_cache(
        db: AsyncSession,
        analyst: User,
        provider_id: str | None = None,
    ) -> int:
        """Clears local intelligence cache entries."""
        stmt = sa.delete(IntelligenceCacheEntry)
        if provider_id:
            stmt = stmt.where(IntelligenceCacheEntry.provider_id == provider_id)
        res = await db.execute(stmt)
        removed = int(res.rowcount or 0)
        await record_audit_event(
            db=db,
            event_type="external_intel_cache_invalidated",
            outcome="success",
            actor_id=analyst.id,
            target_id=provider_id or "all",
            details={"entries_removed": removed},
        )
        await db.flush()
        return removed

    @staticmethod
    async def get_telemetry(db: AsyncSession) -> dict[str, Any]:
        """Computes authentic intelligence telemetry from persisted lookups and cache."""
        statuses = await IntelligenceService.list_provider_statuses(db)
        total_lookups = int(
            (await db.execute(sa.select(sa.func.count(IntelligenceLookup.id)))).scalar() or 0
        )
        total_results = int(
            (await db.execute(sa.select(sa.func.count(IntelligenceResult.id)))).scalar() or 0
        )
        cache_hits = int(
            (
                await db.execute(
                    sa.select(sa.func.count(IntelligenceResult.id)).where(
                        IntelligenceResult.cache_hit.is_(True)
                    )
                )
            ).scalar()
            or 0
        )
        verdict_rows = (
            await db.execute(
                sa.select(IntelligenceLookup.summary_verdict, sa.func.count(IntelligenceLookup.id)).group_by(
                    IntelligenceLookup.summary_verdict
                )
            )
        ).all()
        verdict_dist = {row[0]: int(row[1]) for row in verdict_rows}

        return {
            "globally_enabled": settings.EXTERNAL_INTEL_ENABLED,
            "providers_total": len(statuses),
            "providers_configured": sum(1 for s in statuses if s["is_configured"]),
            "providers_enabled": sum(1 for s in statuses if s["status"] == IntelProviderStatus.CONFIGURED.value),
            "total_lookups": total_lookups,
            "cache_hit_rate": round((cache_hits / total_results) * 100.0, 1) if total_results > 0 else 0.0,
            "verdict_distribution": verdict_dist,
        }
