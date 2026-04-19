"""
Reporting module.

Produces plain-text and Markdown summaries suitable for management
information packs, audit committee reports, and JIRA / Confluence export.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from . import assessment, database as db


def management_summary(as_of: date | None = None) -> str:
    """A one-page Markdown summary of ICS status."""
    as_of = as_of or date.today()
    kpis = assessment.portfolio_kpis(as_of)
    risks = db.fetch_all("risks")

    residuals = sorted(
        (assessment.residual_risk(r, as_of) for r in risks),
        key=lambda x: x["residual_score"],
        reverse=True,
    )
    top_risks = residuals[:5]

    lines = [
        f"# Internal Control System - Management Summary",
        f"_As of {kpis['as_of']}_",
        "",
        "## Portfolio KPIs",
        "",
        f"- **Controls in scope:** {kpis['control_count']} "
        f"(of which {kpis['key_control_count']} key controls)",
        f"- **Mean effectiveness:** {kpis['mean_effectiveness']:.1%}",
        f"- **Effective:** {kpis['pct_effective']}%  |  "
        f"**Needs improvement:** {kpis['pct_needs_improvement']}%  |  "
        f"**Ineffective:** {kpis['pct_ineffective']}%",
        f"- **Tests current:** {kpis['pct_tests_current']}%",
        f"- **Open deficiencies:** {kpis['open_deficiencies']} "
        f"(material weaknesses: {kpis['material_weaknesses']})",
        "",
        "## Top 5 residual risks",
        "",
        "| Rank | Risk | Inherent | Controls | Eff. | Residual | Rating |",
        "|---|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(top_risks, 1):
        lines.append(
            f"| {i} | {r['title']} | {r['inherent_score']} | "
            f"{r['control_count']} | "
            f"{r['mean_control_effectiveness']:.0%} | "
            f"{r['residual_score']} | {r['residual_rating']} |"
        )

    lines += ["", _deficiency_section()]
    return "\n".join(lines)


def _deficiency_section() -> str:
    deficiencies = [
        d for d in db.fetch_all("deficiencies")
        if d["status"] in ("Open", "In Remediation")
    ]
    if not deficiencies:
        return "## Open deficiencies\n\nNone reported."

    lines = ["## Open deficiencies", "",
             "| ID | Control | Severity | Status | Target |",
             "|---|---|---|---|---|"]
    for d in sorted(deficiencies, key=lambda x: x["severity"], reverse=True):
        lines.append(
            f"| {d['id']} | {d['control_id']} | {d['severity']} | "
            f"{d['status']} | {d['target_closure'] or '-'} |"
        )
    return "\n".join(lines)


def write_report(path: Path, as_of: date | None = None) -> Path:
    """Render and persist the management summary to disk."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(management_summary(as_of), encoding="utf-8")
    return path
