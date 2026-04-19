"""
Command-line interface.

Run with:
    python -m ics_system.cli init
    python -m ics_system.cli seed
    python -m ics_system.cli report
    python -m ics_system.cli list controls
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import assessment, database as db, reporting
from .seed_data import seed


def _cmd_init(args: argparse.Namespace) -> None:
    db.init_db(Path(args.db))
    print(f"Initialised database at {args.db}")


def _cmd_seed(args: argparse.Namespace) -> None:
    seed(Path(args.db))
    print(f"Seeded database at {args.db}")


def _cmd_report(args: argparse.Namespace) -> None:
    out = Path(args.output) if args.output else None
    if out:
        reporting.write_report(out)
        print(f"Report written to {out}")
    else:
        print(reporting.management_summary())


def _cmd_list(args: argparse.Namespace) -> None:
    rows = db.fetch_all(args.table)
    print(json.dumps(rows, indent=2, ensure_ascii=False))


def _cmd_kpis(args: argparse.Namespace) -> None:
    print(json.dumps(assessment.portfolio_kpis(), indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ics", description="Internal Control System - command-line tools."
    )
    parser.add_argument(
        "--db", default=str(db.DEFAULT_DB_PATH),
        help="Path to the SQLite database (default: ics.db)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Create schema").set_defaults(func=_cmd_init)
    sub.add_parser("seed", help="Populate sample data").set_defaults(func=_cmd_seed)

    report_p = sub.add_parser("report", help="Generate management summary")
    report_p.add_argument("-o", "--output", help="Write report to this path")
    report_p.set_defaults(func=_cmd_report)

    list_p = sub.add_parser("list", help="Dump a table as JSON")
    list_p.add_argument(
        "table",
        choices=["risks", "controls", "control_tests", "deficiencies", "audit_log"],
    )
    list_p.set_defaults(func=_cmd_list)

    sub.add_parser("kpis", help="Print portfolio KPIs").set_defaults(func=_cmd_kpis)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
