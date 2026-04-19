# ICS Digital

A lightweight digitisation of an **Internal Control System (ICS / IKS)**, aligned with the **COSO 2013 Internal Control – Integrated Framework** and terminology used in Austrian and wider EU financial-services practice.

The goal is not to replace a full GRC suite - it is to demonstrate how a disciplined control framework can be expressed as auditable, testable, and versioned code: controls as data, testing as workflow, deficiencies as tracked artefacts.

## What it does

- **Control catalogue** – controls mapped to COSO components, with type (preventive / detective / corrective), nature (manual / automated / IT-dependent), frequency, first- and second-line ownership, and key-control flag.
- **Risk register** – risks scored on a 5×5 likelihood × impact matrix, with inherent and residual ratings.
- **Control testing** – sample-based testing with exception rate, evidence reference, and tester attribution.
- **Deficiency management** – findings classified as *control deficiency*, *significant deficiency*, or *material weakness*, with remediation plan and target closure.
- **Assessment engine** – effectiveness scoring from the last three tests, residual risk computation, test-currency checks.
- **Audit trail** – every mutation is logged with timestamp, actor, entity, and detail.
- **Management reporting** – one-page Markdown summary suitable for an audit committee pack.
- **Streamlit dashboard** – interactive view of portfolio KPIs, residual risk heat map, and open deficiencies.

## Architecture

```
ics_system/
├── models.py        # Dataclasses + COSO enumerations
├── database.py      # SQLite schema and persistence layer
├── assessment.py    # Effectiveness, residual risk, portfolio KPIs
├── reporting.py     # Markdown management summary
├── seed_data.py     # Realistic sample ICS for demos and tests
└── cli.py           # Command-line interface
dashboard.py         # Streamlit application
tests/               # pytest unit tests
```

## Quickstart

```bash
# 1. Install
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Initialise and seed
python -m ics_system.cli init
python -m ics_system.cli seed

# 3. Explore
python -m ics_system.cli kpis
python -m ics_system.cli report -o reports/summary.md
python -m ics_system.cli list controls

# 4. Dashboard
streamlit run dashboard.py
```

## Design choices

**Why SQLite?** The ICS is read-heavy and single-tenant in the demo scenario; a file-backed relational store keeps the project self-contained and the schema inspectable without additional infrastructure. Swapping in PostgreSQL or SQL Server requires changing only the connection helper.

**Why dataclasses, not an ORM?** The model layer stays transparent for auditors - every control attribute is visible in one file. An ORM would add indirection without corresponding benefit at this scale.

**Why COSO 2013?** It remains the reference framework for internal control over financial reporting and integrates cleanly with sectoral regimes (SOX, MiFID II, WAG, MAR, DORA, GDPR). The five components map directly onto the `COSOComponent` enum.

**Residual risk logic.** Residual score = inherent score × (1 − mean effectiveness of mapped controls). Risks without mapped controls remain at their inherent score - the conservative treatment for a first-pass assessment.

**Staleness rules.** A control counts as "currently tested" only if the most recent test falls inside a frequency-specific window (e.g. 120 days for monthly controls). Controls flagged as stale show up in the dashboard regardless of their last test result.

## Regulatory context

The included sample data reflects a financial-services scenario with controls addressing:

- MiFID II pre-trade suitability (automated limit check)
- Financial reporting integrity (four-eyes journal review)
- GDPR access governance (quarterly access recertification)
- MAR market abuse (insider list maintenance, PAD pre-clearance)
- DORA ICT third-party risk (critical provider exit testing)

These are illustrative; real implementations would extend the catalogue to cover the full control universe.

## Tests

```bash
pytest
```

Tests cover risk scoring, effectiveness computation, residual risk derivation for uncontrolled risks, and test-staleness detection.

## Roadmap

- Export to Excel and PDF for audit committee distribution
- Configurable risk appetite per category, with breach alerts
- Control-owner attestation workflow
- Integration with ticketing systems (JIRA / ServiceNow) for deficiency remediation
- Basic role-based access control on the dashboard

## License

MIT
