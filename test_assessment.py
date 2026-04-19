"""Tests for the core assessment logic."""

from __future__ import annotations

import tempfile
from datetime import date, timedelta
from pathlib import Path

import pytest

from ics_system import assessment, database as db
from ics_system.models import (
    COSOComponent, Control, ControlNature, ControlTest, ControlType,
    Frequency, Risk, RiskImpact, RiskLikelihood, TestResult,
)


@pytest.fixture()
def tmp_db():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "test.db"
        db.init_db(path)
        # Monkey-patch the default path so assessment functions read the test DB.
        original = db.DEFAULT_DB_PATH
        db.DEFAULT_DB_PATH = path
        try:
            yield path
        finally:
            db.DEFAULT_DB_PATH = original


def test_risk_scoring():
    r = Risk(
        title="X", description="Y", category="Compliance",
        likelihood=RiskLikelihood.POSSIBLE, impact=RiskImpact.MAJOR, owner="A",
    )
    assert r.inherent_score == 12          # 3 x 4
    assert r.inherent_rating == "Medium"


def test_effectiveness_score_empty(tmp_db):
    assert assessment.effectiveness_score("unknown") == 0.0


def test_effectiveness_score_with_tests(tmp_db):
    risk = Risk(
        title="R", description="R", category="Financial",
        likelihood=RiskLikelihood.LIKELY, impact=RiskImpact.SEVERE, owner="O",
    )
    db.insert_risk(risk, db_path=tmp_db)
    control = Control(
        title="C", description="C",
        coso_component=COSOComponent.CONTROL_ACTIVITIES,
        control_type=ControlType.PREVENTIVE,
        control_nature=ControlNature.AUTOMATED,
        frequency=Frequency.DAILY,
        owner="Owner", reviewer="Reviewer", risk_ids=[risk.id],
    )
    db.insert_control(control, db_path=tmp_db)

    for result in (TestResult.EFFECTIVE, TestResult.PARTIALLY_EFFECTIVE,
                   TestResult.EFFECTIVE):
        t = ControlTest(
            control_id=control.id, tester="T", test_date=date.today(),
            sample_size=10, exceptions_found=0, result=result,
            evidence_reference="ref",
        )
        db.insert_test(t, db_path=tmp_db)

    score = assessment.effectiveness_score(control.id)
    # (1.0 + 0.5 + 1.0) / 3 = 0.833
    assert score == pytest.approx(0.833, abs=0.01)
    assert assessment.effectiveness_rating(score) == "Effective"


def test_residual_risk_without_controls(tmp_db):
    risk = Risk(
        title="Standalone", description="-", category="IT",
        likelihood=RiskLikelihood.ALMOST_CERTAIN, impact=RiskImpact.SEVERE,
        owner="CISO",
    )
    db.insert_risk(risk, db_path=tmp_db)
    stored = db.fetch_all("risks")[0]
    result = assessment.residual_risk(stored)
    assert result["inherent_score"] == 25
    assert result["residual_score"] == 25
    assert result["residual_rating"] == "High"


def test_stale_test_detection(tmp_db):
    risk = Risk(
        title="R", description="R", category="Operational",
        likelihood=RiskLikelihood.POSSIBLE, impact=RiskImpact.MODERATE, owner="O",
    )
    db.insert_risk(risk, db_path=tmp_db)
    control = Control(
        title="Weekly", description="-",
        coso_component=COSOComponent.MONITORING_ACTIVITIES,
        control_type=ControlType.DETECTIVE,
        control_nature=ControlNature.MANUAL,
        frequency=Frequency.WEEKLY,
        owner="O", reviewer="R", risk_ids=[risk.id],
    )
    db.insert_control(control, db_path=tmp_db)
    old_test = ControlTest(
        control_id=control.id, tester="T",
        test_date=date.today() - timedelta(days=200),
        sample_size=5, exceptions_found=0, result=TestResult.EFFECTIVE,
        evidence_reference="ref",
    )
    db.insert_test(old_test, db_path=tmp_db)

    stored_control = db.fetch_all("controls")[0]
    assert assessment.is_test_current(stored_control) is False
