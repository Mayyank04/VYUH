"""Orchestration service for executing threat intelligence scans and managing scan persistence."""

import hashlib
import uuid
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import IndicatorType, ScanType, UserRole
from app.models.scan import Scan, ScanFinding, ScanIndicator
from app.scanner.indicator_extractor import IndicatorExtractor
from app.scanner.message_analyzer import MessageAnalyzer
from app.scanner.rules.base import RuleResult
from app.scanner.scoring import ScoringEngine
from app.scanner.url_analyzer import StaticUrlAnalyzer
from app.schemas.scanner import ScanHistoryItem


class ScanService:
    """Coordinates analyzers, extraction, scoring, and database persistence."""

    def __init__(self) -> None:
        self.url_analyzer = StaticUrlAnalyzer()
        self.message_analyzer = MessageAnalyzer()
        self.indicator_extractor = IndicatorExtractor()

    @staticmethod
    def compute_hash(raw_text: str) -> str:
        """Computes SHA-256 digest of normalized input text for deduplication and indexing."""
        return hashlib.sha256(raw_text.strip().encode("utf-8")).hexdigest()

    async def execute_url_scan(
        self,
        url: str,
        user_id: uuid.UUID | None,
        db: AsyncSession,
    ) -> Scan:
        """Executes static URL analysis, extracts indicators, scores risk, and persists records."""
        cleaned_url = url.strip()
        analysis_res = self.url_analyzer.analyze(cleaned_url)

        # Extract indicators
        extracted_indicators = self.indicator_extractor.extract_all(cleaned_url)
        # Ensure target domain/host is included in indicators if not already present
        if analysis_res.parsed_host:
            host = analysis_res.parsed_host.lower()
            if not any(ind.normalized_value == host for ind in extracted_indicators):
                extracted_indicators.append(
                    self.indicator_extractor.extract_all(f"https://{host}")[0]
                    if self.indicator_extractor.extract_all(f"https://{host}")
                    else None
                )
        extracted_indicators = [ind for ind in extracted_indicators if ind is not None]

        # Calculate explainable score and guidance
        score = ScoringEngine.calculate_score(analysis_res.findings)
        risk_level = ScoringEngine.determine_risk_level(score)
        verdict = ScoringEngine.determine_verdict(risk_level)
        confidence = ScoringEngine.determine_confidence(analysis_res.findings, score)
        summary = ScoringEngine.generate_summary(verdict, analysis_res.findings, score)
        recommendations = ScoringEngine.generate_recommendations(analysis_res.findings, risk_level)

        # Build Scan model
        input_hash = self.compute_hash(cleaned_url)
        scan = Scan(
            user_id=user_id,
            scan_type=ScanType.URL.value,
            raw_input=cleaned_url,
            input_hash=input_hash,
            risk_score=score,
            risk_level=risk_level.value,
            verdict=verdict.value,
            confidence=confidence.value,
            summary=summary,
            recommendations=recommendations,
            scan_metadata=analysis_res.metadata,
        )
        db.add(scan)
        await db.flush()  # Generate scan.id

        # Attach findings
        for f in analysis_res.findings:
            finding = ScanFinding(
                scan_id=scan.id,
                rule_id=f.rule_id,
                category=f.category,
                severity=f.severity.value,
                title=f.title,
                description=f.description,
                evidence=f.evidence,
                score_contribution=f.score_contribution,
            )
            db.add(finding)

        # Attach indicators
        for ind in extracted_indicators:
            indicator = ScanIndicator(
                scan_id=scan.id,
                indicator_type=ind.indicator_type.value,
                raw_value=ind.raw_value,
                normalized_value=ind.normalized_value,
                defanged_value=ind.defanged_value,
                context=ind.context,
            )
            db.add(indicator)

        await db.commit()

        # ThreatGraph sync
        try:
            from app.services.graph_sync import GraphSyncService

            await GraphSyncService.sync_scanner_result(db, scan)
            await db.commit()
        except Exception:
            pass

        # Reload with relationships
        return await self.get_scan_by_id(scan.id, user_id=user_id, user_role=None, db=db, bypass_auth=True)  # type: ignore[return-value]

    async def execute_message_scan(
        self,
        message: str,
        sender: str | None,
        user_id: uuid.UUID | None,
        db: AsyncSession,
    ) -> Scan:
        """Executes message intelligence analysis, extracts indicators, evaluates nested URLs, and persists."""
        cleaned_msg = message.strip()
        analysis_res = self.message_analyzer.analyze(cleaned_msg, sender=sender)

        # Extract all indicators from message body
        extracted_indicators = self.indicator_extractor.extract_all(cleaned_msg)

        # If message contains URLs, also evaluate them statically and merge findings
        all_findings: list[RuleResult] = list(analysis_res.findings)
        seen_rule_ids = {f.rule_id for f in all_findings}

        nested_url_metadata: list[dict[str, Any]] = []
        for ind in extracted_indicators:
            if ind.indicator_type == IndicatorType.URL:
                url_res = self.url_analyzer.analyze(ind.raw_value)
                nested_url_metadata.append(url_res.metadata)
                for uf in url_res.findings:
                    if uf.rule_id not in seen_rule_ids:
                        seen_rule_ids.add(uf.rule_id)
                        all_findings.append(uf)

        # Calculate explainable score and guidance
        score = ScoringEngine.calculate_score(all_findings)
        risk_level = ScoringEngine.determine_risk_level(score)
        verdict = ScoringEngine.determine_verdict(risk_level)
        confidence = ScoringEngine.determine_confidence(all_findings, score)
        summary = ScoringEngine.generate_summary(verdict, all_findings, score)
        recommendations = ScoringEngine.generate_recommendations(all_findings, risk_level)

        input_hash = self.compute_hash(cleaned_msg)
        metadata = {
            **analysis_res.metadata,
            "nested_urls_analyzed": len(nested_url_metadata),
        }

        scan = Scan(
            user_id=user_id,
            scan_type=ScanType.MESSAGE.value,
            raw_input=cleaned_msg,
            input_hash=input_hash,
            risk_score=score,
            risk_level=risk_level.value,
            verdict=verdict.value,
            confidence=confidence.value,
            summary=summary,
            recommendations=recommendations,
            scan_metadata=metadata,
        )
        db.add(scan)
        await db.flush()

        for f in all_findings:
            finding = ScanFinding(
                scan_id=scan.id,
                rule_id=f.rule_id,
                category=f.category,
                severity=f.severity.value,
                title=f.title,
                description=f.description,
                evidence=f.evidence,
                score_contribution=f.score_contribution,
            )
            db.add(finding)

        for ind in extracted_indicators:
            indicator = ScanIndicator(
                scan_id=scan.id,
                indicator_type=ind.indicator_type.value,
                raw_value=ind.raw_value,
                normalized_value=ind.normalized_value,
                defanged_value=ind.defanged_value,
                context=ind.context,
            )
            db.add(indicator)

        await db.commit()

        # ThreatGraph sync
        try:
            from app.services.graph_sync import GraphSyncService

            await GraphSyncService.sync_scanner_result(db, scan)
            await db.commit()
        except Exception:
            pass

        return await self.get_scan_by_id(scan.id, user_id=user_id, user_role=None, db=db, bypass_auth=True)  # type: ignore[return-value]

    async def execute_combined_scan(
        self,
        message: str,
        url: str | None,
        sender: str | None,
        user_id: uuid.UUID | None,
        db: AsyncSession,
    ) -> Scan:
        """Executes multi-vector analysis on message context and explicit target URL."""
        cleaned_msg = message.strip()
        analysis_res = self.message_analyzer.analyze(cleaned_msg, sender=sender)
        all_findings: list[RuleResult] = list(analysis_res.findings)
        seen_rule_ids = {f.rule_id for f in all_findings}

        # Indicators from message
        extracted_indicators = self.indicator_extractor.extract_all(cleaned_msg)

        # Evaluate explicit URL if provided
        url_metadata = {}
        if url and url.strip():
            url_clean = url.strip()
            url_res = self.url_analyzer.analyze(url_clean)
            url_metadata = url_res.metadata
            for uf in url_res.findings:
                if uf.rule_id not in seen_rule_ids:
                    seen_rule_ids.add(uf.rule_id)
                    all_findings.append(uf)

            # Extract indicators from explicit URL
            url_inds = self.indicator_extractor.extract_all(url_clean)
            for u_ind in url_inds:
                if not any(
                    existing.normalized_value == u_ind.normalized_value
                    and existing.indicator_type == u_ind.indicator_type
                    for existing in extracted_indicators
                ):
                    extracted_indicators.append(u_ind)

        # Score combined signals
        score = ScoringEngine.calculate_score(all_findings)
        risk_level = ScoringEngine.determine_risk_level(score)
        verdict = ScoringEngine.determine_verdict(risk_level)
        confidence = ScoringEngine.determine_confidence(all_findings, score)
        summary = ScoringEngine.generate_summary(verdict, all_findings, score)
        recommendations = ScoringEngine.generate_recommendations(all_findings, risk_level)

        combined_raw = f"Message: {cleaned_msg}\nURL: {url or 'None'}\nSender: {sender or 'None'}"
        input_hash = self.compute_hash(combined_raw)

        scan = Scan(
            user_id=user_id,
            scan_type=ScanType.COMBINED.value,
            raw_input=combined_raw,
            input_hash=input_hash,
            risk_score=score,
            risk_level=risk_level.value,
            verdict=verdict.value,
            confidence=confidence.value,
            summary=summary,
            recommendations=recommendations,
            scan_metadata={
                **analysis_res.metadata,
                "explicit_url": url,
                "url_metadata": url_metadata,
            },
        )
        db.add(scan)
        await db.flush()

        for f in all_findings:
            db.add(
                ScanFinding(
                    scan_id=scan.id,
                    rule_id=f.rule_id,
                    category=f.category,
                    severity=f.severity.value,
                    title=f.title,
                    description=f.description,
                    evidence=f.evidence,
                    score_contribution=f.score_contribution,
                )
            )

        for ind in extracted_indicators:
            db.add(
                ScanIndicator(
                    scan_id=scan.id,
                    indicator_type=ind.indicator_type.value,
                    raw_value=ind.raw_value,
                    normalized_value=ind.normalized_value,
                    defanged_value=ind.defanged_value,
                    context=ind.context,
                )
            )

        await db.commit()

        # ThreatGraph sync
        try:
            from app.services.graph_sync import GraphSyncService

            await GraphSyncService.sync_scanner_result(db, scan)
            await db.commit()
        except Exception:
            pass

        return await self.get_scan_by_id(scan.id, user_id=user_id, user_role=None, db=db, bypass_auth=True)  # type: ignore[return-value]

    async def get_scan_by_id(
        self,
        scan_id: uuid.UUID,
        user_id: uuid.UUID | None,
        user_role: str | None,
        db: AsyncSession,
        bypass_auth: bool = False,
    ) -> Scan | None:
        """Retrieves a single scan with eager-loaded findings and indicators, validating ownership."""
        stmt = (
            sa.select(Scan)
            .where(Scan.id == scan_id)
            .options(
                selectinload(Scan.findings),
                selectinload(Scan.indicators),
            )
        )
        res = await db.execute(stmt)
        scan = res.scalar_one_or_none()
        if not scan:
            return None

        if bypass_auth:
            return scan

        # Ownership authorization: Citizens can only read their own scans
        # Analysts and Administrators have organizational / system visibility
        if user_role not in (UserRole.ANALYST.value, UserRole.ADMINISTRATOR.value):
            if scan.user_id != user_id:
                return None

        return scan

    async def get_user_history(
        self,
        user_id: uuid.UUID,
        page: int,
        page_size: int,
        db: AsyncSession,
    ) -> tuple[list[ScanHistoryItem], int]:
        """Returns paginated scan history for an authenticated user."""
        base_query = sa.select(Scan).where(Scan.user_id == user_id)

        # Count total
        count_stmt = sa.select(sa.func.count()).select_from(base_query.subquery())
        total = (await db.execute(count_stmt)).scalar() or 0

        # Query items with eager relationships to get counts
        stmt = (
            base_query.order_by(Scan.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .options(
                selectinload(Scan.findings),
                selectinload(Scan.indicators),
            )
        )
        scans = (await db.execute(stmt)).scalars().all()

        items = [
            ScanHistoryItem(
                id=s.id,
                scan_type=s.scan_type,  # type: ignore[arg-type]
                input_preview=s.raw_input[:100] + ("..." if len(s.raw_input) > 100 else ""),
                risk_score=s.risk_score,
                risk_level=s.risk_level,  # type: ignore[arg-type]
                verdict=s.verdict,  # type: ignore[arg-type]
                confidence=s.confidence,  # type: ignore[arg-type]
                findings_count=len(s.findings),
                indicators_count=len(s.indicators),
                created_at=s.created_at,
            )
            for s in scans
        ]

        return items, total

    async def delete_scan(
        self,
        scan_id: uuid.UUID,
        user_id: uuid.UUID,
        user_role: str,
        db: AsyncSession,
    ) -> bool:
        """Deletes a scan record after verifying user authorization."""
        stmt = sa.select(Scan).where(Scan.id == scan_id)
        scan = (await db.execute(stmt)).scalar_one_or_none()
        if not scan:
            return False

        # Only scan owner or administrator can delete
        if user_role != UserRole.ADMINISTRATOR.value and scan.user_id != user_id:
            return False

        await db.delete(scan)
        await db.commit()
        return True
