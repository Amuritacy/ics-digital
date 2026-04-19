"""
Assessment engine.

Derives:
- control operating effectiveness from test history,
- residual risk from inherent risk and control coverage,
- portfolio-level KPIs used by the reporting and dashboard modules.

The scoring rules here are intentionally explicit and conservative.
They are not a substitute for professional judgement - they are a
repeatable, auditable first pass.
"""

from __future__ import annotations

from datetime import date, timedelta
from statistics import mean
from typing import Iterable

from . import database as db
from .models import TestResult


# ---------------------------------------------------------------------------
# Constants.
# ---------------------------------------------------------------------------

# How recent a test must be for a control to count as "currently tested",
# broken down by test frequency. A monthly control tested eight months ago
# no longer provides assurance.
_STALE_THRESHOLD_DAYS = {
    "Continuous": 30,
    "Daily": 45,
    "Weekly": 60,
    "Monthly": 120,
    "Quarterly": 180,
    "Semi-Annual": 275,
    "Annual": 400,
    "Event-Driven": 400,
}

# Numeric weights used to turn test results into an effectiveness score.
_RESULT_WEIGHT = {
    TestResult.EFFECTIVE.value: 1.00,
    TestResult.PARTIALLY_EFFECTIVE.value: 0.50,
    TestResult.INEFFECTIVE.value: 0.00,
    TestResult.NOT_TESTED.value: 0.00,
}


# ---------------------------------------------------------------------------
# Control-level assessment.
# ---------------------------------------------------------------------------

def effectiveness_score(control_id: str, as_of: date | None = None) -> float:
    """
    Weighted average of the last three tests for a control, in [0.0, 1.0].

    Returns 0.0 if the control has never been tested.
    """
    as_of = as_of or date.today()
    tests = db.fetch_tests_for_control(control_id)
    if not tests:
        return 0.0

    recent = tests[:3]
    weights = [_RESULT_WEIGHT.get(t["result"], 0.0) for t in recent]
    return round(mean(weights), 3)


def effectiveness_rating(score: float) -> str:
    """RAG-style rating from a numeric effectiveness score."""
    if score >= 0.80:
        return "Effective"
    if score >= 0.50:
        return "Needs Improvement"
    return "Ineffective"


def is_test_current(control: dict, as_of: date | None = None) -> bool:
    """True if the control has a test within the staleness threshold."""
    as_of = as_of or date.today()
    tests = db.fetch_tests_for_control(control["id"])
    if not tests:
        return False
    last_test = date.fromisoformat(tests[0]["test_date"])
    threshold = _STALE_THRESHOLD_DAYS.get(control["frequency"], 400)
    return (as_of - last_test) <= timedelta(days=threshold)


# ---------------------------------------------------------------------------
# Risk-level assessment.
# ---------------------------------------------------------------------------

def residual_risk(risk: dict, as_of: date | None = None) -> dict:
    """
    Compute a residual risk view for a single risk.

    Residual score = inherent_score * (1 - mean effectiveness of mapped
    controls). Risks with no controls mapped are left at their inherent
    score, which is the conservative treatment.
    """
    from .models import _LIKELIHOOD_SCORE, _IMPACT_SCORE  # noqa: WPS433

    likelihood = risk["likelihood"]
    impact = risk["impact"]

    # Rebuild inherent score from the stored enum values.
    likelihood_val = next(
        v for k, v in _LIKELIHOOD_SCORE.items() if k.value == likelihood
    )
    impact_val = next(v for k, v in _IMPACT_SCORE.items() if k.value == impact)
    inherent_score = likelihood_val * impact_val

    controls = db.fetch_controls_for_risk(risk["id"])
    if not controls:
        coverage = 0.0
    else:
        coverage = mean(effectiveness_score(c["id"], as_of) for c in controls)

    residual_score = round(inherent_score * (1 - coverage), 2)

    return {
        "risk_id": risk["id"],
        "title": risk["title"],
        "inherent_score": inherent_score,
        "control_count": len(controls),
        "mean_control_effectiveness": round(coverage, 3),
        "residual_score": residual_score,
        "residual_rating": _score_to_rag(residual_score),
    }


def _score_to_rag(score: float) -> str:
    if score >= 15:
        return "High"
    if score >= 8:
        return "Medium"
    if score > 0:
        return "Low"
    return "Negligible"


# ---------------------------------------------------------------------------
# Portfolio-level KPIs.
# ---------------------------------------------------------------------------

def portfolio_kpis(as_of: date | None = None) -> dict:
    """
    High-level KPIs for a management or audit committee pack.
    """
    as_of = as_of or date.today()
    controls = db.fetch_all("controls")
    deficiencies = db.fetch_all("deficiencies")

    if not controls:
        return _empty_kpis()

    scores = [effectiveness_score(c["id"], as_of) for c in controls]
    currents = [is_test_current(c, as_of) for c in controls]
    key_controls = [c for c in controls if c["key_control"]]

    open_deficiencies = [
        d for d in deficiencies if d["status"] in ("Open", "In Remediation")
    ]
    material_weaknesses = [
        d for d in open_deficiencies if d["severity"] == "Material Weakness"
    ]

    return {
        "as_of": as_of.isoformat(),
        "control_count": len(controls),
        "key_control_count": len(key_controls),
        "mean_effectiveness": round(mean(scores), 3) if scores else 0.0,
        "pct_effective": _pct(scores, lambda s: s >= 0.80),
        "pct_needs_improvement": _pct(scores, lambda s: 0.50 <= s < 0.80),
        "pct_ineffective": _pct(scores, lambda s: s < 0.50),
        "pct_tests_current": _pct(currents, bool),
        "open_deficiencies": len(open_deficiencies),
        "material_weaknesses": len(material_weaknesses),
    }


def _pct(values: Iterable, predicate) -> float:
    values = list(values)
    if not values:
        return 0.0
    return round(100 * sum(1 for v in values if predicate(v)) / len(values), 1)


def _empty_kpis() -> dict:
    return {
        "as_of": date.today().isoformat(),
        "control_count": 0,
        "key_control_count": 0,
        "mean_effectiveness": 0.0,
        "pct_effective": 0.0,
        "pct_needs_improvement": 0.0,
        "pct_ineffective": 0.0,
        "pct_tests_current": 0.0,
        "open_deficiencies": 0,
        "material_weaknesses": 0,
    }
