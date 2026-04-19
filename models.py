"""
Core data models for the Internal Control System (ICS).

Aligned with the COSO 2013 Internal Control - Integrated Framework:
five components and seventeen principles. Structures follow the
terminology used in financial services ICS / IKS practice (Austrian
and wider EU context).
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import date, datetime
from enum import Enum
from typing import Optional
import uuid


# ---------------------------------------------------------------------------
# Enumerations - controlled vocabularies used across the ICS.
# ---------------------------------------------------------------------------

class COSOComponent(str, Enum):
    """Five components of the COSO 2013 framework."""
    CONTROL_ENVIRONMENT = "Control Environment"
    RISK_ASSESSMENT = "Risk Assessment"
    CONTROL_ACTIVITIES = "Control Activities"
    INFORMATION_COMMUNICATION = "Information & Communication"
    MONITORING_ACTIVITIES = "Monitoring Activities"


class ControlType(str, Enum):
    PREVENTIVE = "Preventive"
    DETECTIVE = "Detective"
    CORRECTIVE = "Corrective"


class ControlNature(str, Enum):
    MANUAL = "Manual"
    AUTOMATED = "Automated"
    IT_DEPENDENT_MANUAL = "IT-Dependent Manual"


class Frequency(str, Enum):
    CONTINUOUS = "Continuous"
    DAILY = "Daily"
    WEEKLY = "Weekly"
    MONTHLY = "Monthly"
    QUARTERLY = "Quarterly"
    SEMI_ANNUAL = "Semi-Annual"
    ANNUAL = "Annual"
    EVENT_DRIVEN = "Event-Driven"


class RiskLikelihood(str, Enum):
    RARE = "Rare"
    UNLIKELY = "Unlikely"
    POSSIBLE = "Possible"
    LIKELY = "Likely"
    ALMOST_CERTAIN = "Almost Certain"


class RiskImpact(str, Enum):
    INSIGNIFICANT = "Insignificant"
    MINOR = "Minor"
    MODERATE = "Moderate"
    MAJOR = "Major"
    SEVERE = "Severe"


class TestResult(str, Enum):
    EFFECTIVE = "Effective"
    PARTIALLY_EFFECTIVE = "Partially Effective"
    INEFFECTIVE = "Ineffective"
    NOT_TESTED = "Not Tested"


class DeficiencySeverity(str, Enum):
    """Classification aligned with PCAOB / SOX terminology."""
    CONTROL_DEFICIENCY = "Control Deficiency"
    SIGNIFICANT_DEFICIENCY = "Significant Deficiency"
    MATERIAL_WEAKNESS = "Material Weakness"


class DeficiencyStatus(str, Enum):
    OPEN = "Open"
    IN_REMEDIATION = "In Remediation"
    CLOSED = "Closed"
    ACCEPTED = "Risk Accepted"


# ---------------------------------------------------------------------------
# Domain entities.
# ---------------------------------------------------------------------------

# Numeric lookup tables for scoring. Likelihood x Impact -> raw risk score.
_LIKELIHOOD_SCORE = {
    RiskLikelihood.RARE: 1,
    RiskLikelihood.UNLIKELY: 2,
    RiskLikelihood.POSSIBLE: 3,
    RiskLikelihood.LIKELY: 4,
    RiskLikelihood.ALMOST_CERTAIN: 5,
}

_IMPACT_SCORE = {
    RiskImpact.INSIGNIFICANT: 1,
    RiskImpact.MINOR: 2,
    RiskImpact.MODERATE: 3,
    RiskImpact.MAJOR: 4,
    RiskImpact.SEVERE: 5,
}


def _new_id(prefix: str) -> str:
    """Generate a short, human-readable identifier (e.g. CTL-8f3a2b)."""
    return f"{prefix}-{uuid.uuid4().hex[:6]}"


@dataclass
class Risk:
    """A risk identified in the risk register, to which controls are mapped."""
    title: str
    description: str
    category: str                         # e.g. Financial, Operational, Compliance, IT
    likelihood: RiskLikelihood
    impact: RiskImpact
    owner: str
    id: str = field(default_factory=lambda: _new_id("RSK"))
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def inherent_score(self) -> int:
        """Inherent risk score (before controls): likelihood x impact, 1..25."""
        return _LIKELIHOOD_SCORE[self.likelihood] * _IMPACT_SCORE[self.impact]

    @property
    def inherent_rating(self) -> str:
        """RAG band derived from the inherent score."""
        s = self.inherent_score
        if s >= 15:
            return "High"
        if s >= 8:
            return "Medium"
        return "Low"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["likelihood"] = self.likelihood.value
        d["impact"] = self.impact.value
        d["created_at"] = self.created_at.isoformat()
        d["inherent_score"] = self.inherent_score
        d["inherent_rating"] = self.inherent_rating
        return d


@dataclass
class Control:
    """A control activity that mitigates one or more risks."""
    title: str
    description: str
    coso_component: COSOComponent
    control_type: ControlType
    control_nature: ControlNature
    frequency: Frequency
    owner: str                            # Named first-line owner
    reviewer: str                         # Second-line (e.g. Compliance, Risk)
    risk_ids: list[str] = field(default_factory=list)
    key_control: bool = False             # Flagged as SOX / ICS key control
    id: str = field(default_factory=lambda: _new_id("CTL"))
    created_at: datetime = field(default_factory=datetime.utcnow)
    active: bool = True

    def to_dict(self) -> dict:
        d = asdict(self)
        d["coso_component"] = self.coso_component.value
        d["control_type"] = self.control_type.value
        d["control_nature"] = self.control_nature.value
        d["frequency"] = self.frequency.value
        d["created_at"] = self.created_at.isoformat()
        return d


@dataclass
class ControlTest:
    """Evidence of control operating effectiveness at a point in time."""
    control_id: str
    tester: str                           # Who performed the test
    test_date: date
    sample_size: int
    exceptions_found: int
    result: TestResult
    evidence_reference: str               # Link / ticket / document reference
    notes: str = ""
    id: str = field(default_factory=lambda: _new_id("TST"))

    @property
    def exception_rate(self) -> float:
        if self.sample_size == 0:
            return 0.0
        return self.exceptions_found / self.sample_size

    def to_dict(self) -> dict:
        d = asdict(self)
        d["result"] = self.result.value
        d["test_date"] = self.test_date.isoformat()
        d["exception_rate"] = round(self.exception_rate, 4)
        return d


@dataclass
class Deficiency:
    """A finding raised against a control following a failed or partial test."""
    control_id: str
    test_id: Optional[str]
    severity: DeficiencySeverity
    description: str
    raised_by: str
    raised_on: date
    remediation_plan: str = ""
    target_closure: Optional[date] = None
    status: DeficiencyStatus = DeficiencyStatus.OPEN
    id: str = field(default_factory=lambda: _new_id("DEF"))

    def to_dict(self) -> dict:
        d = asdict(self)
        d["severity"] = self.severity.value
        d["status"] = self.status.value
        d["raised_on"] = self.raised_on.isoformat()
        d["target_closure"] = (
            self.target_closure.isoformat() if self.target_closure else None
        )
        return d


__all__ = [
    "COSOComponent",
    "ControlType",
    "ControlNature",
    "Frequency",
    "RiskLikelihood",
    "RiskImpact",
    "TestResult",
    "DeficiencySeverity",
    "DeficiencyStatus",
    "Risk",
    "Control",
    "ControlTest",
    "Deficiency",
]
