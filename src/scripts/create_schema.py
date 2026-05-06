from __future__ import annotations

import argparse
import sys
from pathlib import Path

schema_dir = Path(__file__).resolve().parent
code_root = schema_dir.parent

sys.path.insert(0, str(code_root))

from shared.config.environment import load_environment
from shared.database.connection import get_database_engine

from shared.database.base import Base

import shared.database.models.accounts
import shared.database.models.events
import shared.database.models.attendance_records
import shared.database.models.departments
import shared.database.models.devices
import shared.database.models.employee_samples
import shared.database.models.employees
import shared.database.models.recognition_log
import shared.database.models.review_cases
import shared.database.models.spam_list
import shared.database.models.unknown_faces

def create_schema(echo: bool = False, drop_existing: bool = False) -> None:
    load_environment()
    engine = get_database_engine(echo=echo)
    if drop_existing:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create PostgreSQL schema from SQLAlchemy models",
    )
    parser.add_argument(
        "--echo-sql",
        action="store_true",
        help="Echo SQL statements while creating schema",
    )
    parser.add_argument(
        "--drop-existing",
        action="store_true",
        help="Drop all existing tables before creating new ones",
    )
    args = parser.parse_args(argv)

    create_schema(echo=args.echo_sql, drop_existing=args.drop_existing)
    print("Schema creation completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
