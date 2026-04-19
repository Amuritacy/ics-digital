"""
SQLite persistence layer for the ICS.

Keeps the schema narrow and aligned with the dataclasses in models.py.
Uses a single connection helper so the CLI, dashboard, and tests share
the same database file without code duplication.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable, Iterator

from .models import (
    Control,
    ControlTest,
    Deficiency,
    Risk,
)

DEFAULT_DB_PATH = Path("ics.db")


SCHEMA = """
CREATE TABLE IF NOT EXISTS risks (
    id             TEXT PRIMARY KEY,
    title          TEXT NOT NULL,
    description    TEXT NOT NULL,
    category       TEXT NOT NULL,
    likelihood     TEXT NOT NULL,
    impact         TEXT NOT NULL,
    owner          TEXT NOT NULL,
    created_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS controls (
    id              TEXT PRIMARY KEY,
    title           TEXT NOT NULL,
    description     TEXT NOT NULL,
    coso_component  TEXT NOT NULL,
    control_type    TEXT NOT NULL,
    control_nature  TEXT NOT NULL,
    frequency       TEXT NOT NULL,
    owner           TEXT NOT NULL,
    reviewer        TEXT NOT NULL,
    key_control     INTEGER NOT NULL DEFAULT 0,
    active          INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS control_risk_map (
    control_id  TEXT NOT NULL,
    risk_id     TEXT NOT NULL,
    PRIMARY KEY (control_id, risk_id),
    FOREIGN KEY (control_id) REFERENCES controls(id) ON DELETE CASCADE,
    FOREIGN KEY (risk_id)    REFERENCES risks(id)    ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS control_tests (
    id                  TEXT PRIMARY KEY,
    control_id          TEXT NOT NULL,
    tester              TEXT NOT NULL,
    test_date           TEXT NOT NULL,
    sample_size         INTEGER NOT NULL,
    exceptions_found    INTEGER NOT NULL,
    result              TEXT NOT NULL,
    evidence_reference  TEXT NOT NULL,
    notes               TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (control_id) REFERENCES controls(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS deficiencies (
    id                  TEXT PRIMARY KEY,
    control_id          TEXT NOT NULL,
    test_id             TEXT,
    severity            TEXT NOT NULL,
    description         TEXT NOT NULL,
    raised_by           TEXT NOT NULL,
    raised_on           TEXT NOT NULL,
    remediation_plan    TEXT NOT NULL DEFAULT '',
    target_closure      TEXT,
    status              TEXT NOT NULL,
    FOREIGN KEY (control_id) REFERENCES controls(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audit_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp   TEXT NOT NULL,
    actor       TEXT NOT NULL,
    action      TEXT NOT NULL,
    entity      TEXT NOT NULL,
    entity_id   TEXT NOT NULL,
    details     TEXT
);
"""


@contextmanager
def connect(db_path: Path = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a configured SQLite connection."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create all tables if they do not already exist."""
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


# ---------------------------------------------------------------------------
# Audit trail helper.
# ---------------------------------------------------------------------------

def _log(
    conn: sqlite3.Connection,
    actor: str,
    action: str,
    entity: str,
    entity_id: str,
    details: str = "",
) -> None:
    from datetime import datetime
    conn.execute(
        "INSERT INTO audit_log (timestamp, actor, action, entity, entity_id, details)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (datetime.utcnow().isoformat(), actor, action, entity, entity_id, details),
    )


# ---------------------------------------------------------------------------
# Insert operations.
# ---------------------------------------------------------------------------

def insert_risk(risk: Risk, actor: str = "system", db_path: Path = DEFAULT_DB_PATH) -> None:
    with connect(db_path) as conn:
        conn.execute(
            "INSERT INTO risks (id, title, description, category, likelihood, impact,"
            " owner, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                risk.id,
                risk.title,
                risk.description,
                risk.category,
                risk.likelihood.value,
                risk.impact.value,
                risk.owner,
                risk.created_at.isoformat(),
            ),
        )
        _log(conn, actor, "CREATE", "Risk", risk.id, risk.title)


def insert_control(
    control: Control, actor: str = "system", db_path: Path = DEFAULT_DB_PATH
) -> None:
    with connect(db_path) as conn:
        conn.execute(
            "INSERT INTO controls (id, title, description, coso_component, control_type,"
            " control_nature, frequency, owner, reviewer, key_control, active, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                control.id,
                control.title,
                control.description,
                control.coso_component.value,
                control.control_type.value,
                control.control_nature.value,
                control.frequency.value,
                control.owner,
                control.reviewer,
                int(control.key_control),
                int(control.active),
                control.created_at.isoformat(),
            ),
        )
        for risk_id in control.risk_ids:
            conn.execute(
                "INSERT OR IGNORE INTO control_risk_map (control_id, risk_id)"
                " VALUES (?, ?)",
                (control.id, risk_id),
            )
        _log(conn, actor, "CREATE", "Control", control.id, control.title)


def insert_test(
    test: ControlTest, actor: str = "system", db_path: Path = DEFAULT_DB_PATH
) -> None:
    with connect(db_path) as conn:
        conn.execute(
            "INSERT INTO control_tests (id, control_id, tester, test_date, sample_size,"
            " exceptions_found, result, evidence_reference, notes)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                test.id,
                test.control_id,
                test.tester,
                test.test_date.isoformat(),
                test.sample_size,
                test.exceptions_found,
                test.result.value,
                test.evidence_reference,
                test.notes,
            ),
        )
        _log(
            conn, actor, "CREATE", "ControlTest", test.id,
            f"Control={test.control_id} Result={test.result.value}",
        )


def insert_deficiency(
    deficiency: Deficiency, actor: str = "system", db_path: Path = DEFAULT_DB_PATH
) -> None:
    with connect(db_path) as conn:
        conn.execute(
            "INSERT INTO deficiencies (id, control_id, test_id, severity, description,"
            " raised_by, raised_on, remediation_plan, target_closure, status)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                deficiency.id,
                deficiency.control_id,
                deficiency.test_id,
                deficiency.severity.value,
                deficiency.description,
                deficiency.raised_by,
                deficiency.raised_on.isoformat(),
                deficiency.remediation_plan,
                deficiency.target_closure.isoformat() if deficiency.target_closure else None,
                deficiency.status.value,
            ),
        )
        _log(conn, actor, "CREATE", "Deficiency", deficiency.id, deficiency.severity.value)


# ---------------------------------------------------------------------------
# Read operations.
# ---------------------------------------------------------------------------

def fetch_all(table: str, db_path: Path = DEFAULT_DB_PATH) -> list[dict]:
    allowed = {"risks", "controls", "control_tests", "deficiencies", "audit_log"}
    if table not in allowed:
        raise ValueError(f"Table {table!r} is not exposed for direct reads.")
    with connect(db_path) as conn:
        rows: Iterable[sqlite3.Row] = conn.execute(f"SELECT * FROM {table}").fetchall()
        return [dict(r) for r in rows]


def fetch_controls_for_risk(risk_id: str, db_path: Path = DEFAULT_DB_PATH) -> list[dict]:
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT c.* FROM controls c"
            " JOIN control_risk_map m ON m.control_id = c.id"
            " WHERE m.risk_id = ?",
            (risk_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def fetch_tests_for_control(control_id: str, db_path: Path = DEFAULT_DB_PATH) -> list[dict]:
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM control_tests WHERE control_id = ? ORDER BY test_date DESC",
            (control_id,),
        ).fetchall()
        return [dict(r) for r in rows]
