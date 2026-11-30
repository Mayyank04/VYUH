"""SQLAlchemy models for Threat Scanner entities (Scans, Findings, Indicators)."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ConfidenceLevel, IndicatorType, RiskLevel, ScanType, ScanVerdict

if TYPE_CHECKING:
    from app.models.user import User


class Scan(Base):
    """Represents an executed threat intelligence scan."""

    __tablename__ = "scans"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    scan_type: Mapped[str] = mapped_column(
        sa.String(32), default=ScanType.URL.value, index=True, nullable=False
    )
    raw_input: Mapped[str] = mapped_column(sa.Text, nullable=False)
    input_hash: Mapped[str] = mapped_column(sa.String(64), index=True, nullable=False)

    risk_score: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    risk_level: Mapped[str] = mapped_column(
        sa.String(32), default=RiskLevel.INFORMATIONAL.value, index=True, nullable=False
    )
    verdict: Mapped[str] = mapped_column(
        sa.String(64), default=ScanVerdict.NO_SIGNIFICANT_SIGNAL.value, nullable=False
    )
    confidence: Mapped[str] = mapped_column(
        sa.String(32), default=ConfidenceLevel.LOW.value, nullable=False
    )

    summary: Mapped[str] = mapped_column(sa.Text, nullable=False)
    recommendations: Mapped[list[dict[str, Any]]] = mapped_column(sa.JSON, default=list, nullable=False)
    scan_metadata: Mapped[dict[str, Any]] = mapped_column(sa.JSON, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        index=True,
        nullable=False,
    )

    # Relationships
    user: Mapped["User | None"] = relationship("User", back_populates="scans")
    findings: Mapped[list["ScanFinding"]] = relationship(
        "ScanFinding",
        back_populates="scan",
        cascade="all, delete-orphan",
        order_by="desc(ScanFinding.score_contribution)",
    )
    indicators: Mapped[list["ScanIndicator"]] = relationship(
        "ScanIndicator",
        back_populates="scan",
        cascade="all, delete-orphan",
    )


class ScanFinding(Base):
    """Represents an individual rule match or heuristic finding within a scan."""

    __tablename__ = "scan_findings"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    scan_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True
    )

    rule_id: Mapped[str] = mapped_column(sa.String(64), index=True, nullable=False)
    category: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    severity: Mapped[str] = mapped_column(
        sa.String(32), default=RiskLevel.INFORMATIONAL.value, index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    description: Mapped[str] = mapped_column(sa.Text, nullable=False)
    evidence: Mapped[dict[str, Any]] = mapped_column(sa.JSON, default=dict, nullable=False)
    score_contribution: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationship
    scan: Mapped["Scan"] = relationship("Scan", back_populates="findings")


class ScanIndicator(Base):
    """Represents an extracted security indicator (URL, domain, IP, email, phone) from the scan."""

    __tablename__ = "scan_indicators"

    id: Mapped[uuid.UUID] = mapped_column(sa.Uuid, primary_key=True, default=uuid.uuid4)
    scan_id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid, sa.ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True
    )

    indicator_type: Mapped[str] = mapped_column(
        sa.String(32), default=IndicatorType.URL.value, index=True, nullable=False
    )
    raw_value: Mapped[str] = mapped_column(sa.Text, nullable=False)
    normalized_value: Mapped[str] = mapped_column(sa.String(1024), index=True, nullable=False)
    defanged_value: Mapped[str] = mapped_column(sa.String(1024), nullable=False)
    context: Mapped[dict[str, Any]] = mapped_column(sa.JSON, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )

    # Relationship
    scan: Mapped["Scan"] = relationship("Scan", back_populates="indicators")
