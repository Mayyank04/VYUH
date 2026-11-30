"""Base classes and data models for threat scanner heuristic rules."""

from dataclasses import dataclass, field
from typing import Any

from app.models.enums import RiskLevel


@dataclass(frozen=True)
class RuleResult:
    """Represents a matched rule finding during static analysis."""

    rule_id: str
    category: str
    severity: RiskLevel
    title: str
    description: str
    evidence: dict[str, Any] = field(default_factory=dict)
    score_contribution: int = 0
