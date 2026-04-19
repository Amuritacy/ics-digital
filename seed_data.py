"""
Sample data seeder.

Creates a realistic, if compact, ICS baseline in the configured SQLite
database. Useful for demos, walkthroughs, and automated tests.

Scenario: a mid-sized financial services firm subject to MiFID II, MAR,
and GDPR obligations.
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from . import database as db
from .models import (
    COSOComponent,
    Control,
    ControlNature,
    ControlTest,
    ControlType,
    Deficiency,
    DeficiencySeverity,
    DeficiencyStatus,
    Frequency,
    Risk,
    RiskImpact,
    RiskLikelihood,
    TestResult,
)


def seed(db_path: Path = db.DEFAULT_DB_PATH, actor: str = "seeder") -> None:
    """Populate the database with a small, opinionated baseline."""
    db.init_db(db_path)

    # -------- Risks -----------------------------------------------------
    r1 = Risk(
        title="Unauthorised market orders",
        description=(
            "Trading staff could place orders outside of mandated position or "
            "product limits, breaching MiFID II suitability requirements."
        ),
        category="Compliance",
        likelihood=RiskLikelihood.POSSIBLE,
        impact=RiskImpact.MAJOR,
        owner="Head of Trading",
    )
    r2 = Risk(
        title="Inaccurate financial reporting",
        description=(
            "Period-end journal entries could be posted without independent "
            "review, leading to misstatement of the consolidated accounts."
        ),
        category="Financial",
        likelihood=RiskLikelihood.UNLIKELY,
        impact=RiskImpact.SEVERE,
        owner="Group CFO",
    )
    r3 = Risk(
        title="Unauthorised access to client data",
        description=(
            "Dormant privileged accounts in the CRM could be exploited, "
            "exposing personal data subject to GDPR."
        ),
        category="IT",
        likelihood=RiskLikelihood.LIKELY,
        impact=RiskImpact.MAJOR,
        owner="CISO",
    )
    r4 = Risk(
        title="Market abuse - insider dealing",
        description=(
            "Employees on the insider list could trade on price-sensitive "
            "information, breaching MAR obligations."
        ),
        category="Compliance",
        likelihood=RiskLikelihood.UNLIKELY,
        impact=RiskImpact.SEVERE,
        owner="Head of Compliance",
    )
    r5 = Risk(
        title="Third-party service disruption",
        description=(
            "A material ICT provider outage could disrupt client-facing "
            "services, with DORA reportable consequences."
        ),
        category="Operational",
        likelihood=RiskLikelihood.POSSIBLE,
        impact=RiskImpact.MAJOR,
        owner="Head of Operations",
    )
    for r in (r1, r2, r3, r4, r5):
        db.insert_risk(r, actor=actor, db_path=db_path)

    # -------- Controls --------------------------------------------------
    c1 = Control(
        title="Pre-trade limit check",
        description=(
            "Order management system blocks any order that exceeds the "
            "configured position or notional limits for the trading desk."
        ),
        coso_component=COSOComponent.CONTROL_ACTIVITIES,
        control_type=ControlType.PREVENTIVE,
        control_nature=ControlNature.AUTOMATED,
        frequency=Frequency.CONTINUOUS,
        owner="Trading IT",
        reviewer="Market Risk",
        risk_ids=[r1.id],
        key_control=True,
    )
    c2 = Control(
        title="Journal entry four-eyes review",
        description=(
            "Every manual journal entry above EUR 50,000 requires preparer "
            "and reviewer sign-off before posting in SAP."
        ),
        coso_component=COSOComponent.CONTROL_ACTIVITIES,
        control_type=ControlType.PREVENTIVE,
        control_nature=ControlNature.IT_DEPENDENT_MANUAL,
        frequency=Frequency.DAILY,
        owner="Financial Controller",
        reviewer="Group CFO",
        risk_ids=[r2.id],
        key_control=True,
    )
    c3 = Control(
        title="Quarterly access recertification",
        description=(
            "CRM privileged access is reviewed quarterly by the system owner; "
            "any dormant account is revoked within five business days."
        ),
        coso_component=COSOComponent.MONITORING_ACTIVITIES,
        control_type=ControlType.DETECTIVE,
        control_nature=ControlNature.MANUAL,
        frequency=Frequency.QUARTERLY,
        owner="CRM System Owner",
        reviewer="CISO",
        risk_ids=[r3.id],
        key_control=True,
    )
    c4 = Control(
        title="Insider list maintenance",
        description=(
            "The Compliance team updates the MAR insider list within one "
            "business day of any change in project status or personnel."
        ),
        coso_component=COSOComponent.INFORMATION_COMMUNICATION,
        control_type=ControlType.PREVENTIVE,
        control_nature=ControlNature.MANUAL,
        frequency=Frequency.EVENT_DRIVEN,
        owner="Compliance Officer",
        reviewer="Head of Compliance",
        risk_ids=[r4.id],
    )
    c5 = Control(
        title="Personal account dealing pre-clearance",
        description=(
            "All employees on the insider list must obtain written "
            "pre-clearance before any personal account transaction."
        ),
        coso_component=COSOComponent.CONTROL_ACTIVITIES,
        control_type=ControlType.PREVENTIVE,
        control_nature=ControlNature.MANUAL,
        frequency=Frequency.EVENT_DRIVEN,
        owner="Compliance Officer",
        reviewer="Head of Compliance",
        risk_ids=[r4.id],
        key_control=True,
    )
    c6 = Control(
        title="Critical ICT provider exit testing",
        description=(
            "Each DORA-critical third-party provider has a tested exit plan "
            "rehearsed at least annually."
        ),
        coso_component=COSOComponent.MONITORING_ACTIVITIES,
        control_type=ControlType.CORRECTIVE,
        control_nature=ControlNature.MANUAL,
        frequency=Frequency.ANNUAL,
        owner="Vendor Management",
        reviewer="Operational Risk",
        risk_ids=[r5.id],
    )
    for c in (c1, c2, c3, c4, c5, c6):
        db.insert_control(c, actor=actor, db_path=db_path)

    # -------- Tests -----------------------------------------------------
    today = date.today()
    tests = [
        ControlTest(
            control_id=c1.id, tester="Internal Audit",
            test_date=today - timedelta(days=20),
            sample_size=50, exceptions_found=0,
            result=TestResult.EFFECTIVE,
            evidence_reference="IA-2025-TR-014",
            notes="Limit breach simulation passed.",
        ),
        ControlTest(
            control_id=c2.id, tester="Internal Audit",
            test_date=today - timedelta(days=35),
            sample_size=40, exceptions_found=2,
            result=TestResult.PARTIALLY_EFFECTIVE,
            evidence_reference="IA-2025-FIN-009",
            notes="Two entries posted without second approver.",
        ),
        ControlTest(
            control_id=c3.id, tester="IT Risk",
            test_date=today - timedelta(days=55),
            sample_size=20, exceptions_found=5,
            result=TestResult.INEFFECTIVE,
            evidence_reference="ITR-2025-Q1-003",
            notes="Five dormant privileged accounts not revoked.",
        ),
        ControlTest(
            control_id=c5.id, tester="Compliance Testing",
            test_date=today - timedelta(days=10),
            sample_size=15, exceptions_found=0,
            result=TestResult.EFFECTIVE,
            evidence_reference="CT-2025-PAD-07",
        ),
    ]
    for t in tests:
        db.insert_test(t, actor=actor, db_path=db_path)

    # -------- Deficiencies ---------------------------------------------
    deficiencies = [
        Deficiency(
            control_id=c2.id, test_id=tests[1].id,
            severity=DeficiencySeverity.SIGNIFICANT_DEFICIENCY,
            description=(
                "Segregation of duties in manual journal posting is "
                "inconsistently enforced."
            ),
            raised_by="Internal Audit",
            raised_on=today - timedelta(days=30),
            remediation_plan=(
                "Configure SAP workflow to hard-block posting without a "
                "second approver; target Q3."
            ),
            target_closure=today + timedelta(days=60),
            status=DeficiencyStatus.IN_REMEDIATION,
        ),
        Deficiency(
            control_id=c3.id, test_id=tests[2].id,
            severity=DeficiencySeverity.MATERIAL_WEAKNESS,
            description=(
                "Dormant privileged CRM accounts not revoked within policy "
                "timeline, raising GDPR exposure."
            ),
            raised_by="IT Risk",
            raised_on=today - timedelta(days=50),
            remediation_plan=(
                "Automate monthly dormant account detection and revocation."
            ),
            target_closure=today + timedelta(days=30),
            status=DeficiencyStatus.OPEN,
        ),
    ]
    for d in deficiencies:
        db.insert_deficiency(d, actor=actor, db_path=db_path)
