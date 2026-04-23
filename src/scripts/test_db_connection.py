
from __future__ import annotations

import argparse
import os
import sys
from dotenv import load_dotenv

load_dotenv()


def try_psycopg2(dsn: str, timeout: int) -> bool:
    try:
        import psycopg2

        conn = psycopg2.connect(dsn, connect_timeout=int(timeout))
        conn.close()
        print("Connected using psycopg2")
        return True
    except Exception as exc:  # pragma: no cover - integration helper
        print(f"psycopg2 connection failed: {exc}")
        return False


def try_sqlalchemy(dsn: str, timeout: int) -> bool:
    try:
        from sqlalchemy import create_engine

        # Some drivers accept connect_args={'connect_timeout': timeout}
        engine = create_engine(dsn, connect_args={"connect_timeout": int(timeout)})
        conn = engine.connect()
        conn.close()
        print("Connected using SQLAlchemy")
        return True
    except Exception as exc:  # pragma: no cover - integration helper
        print(f"SQLAlchemy connection failed: {exc}")
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Test a PostgreSQL database connection")
    parser.add_argument("--dsn", help="Database DSN/URL (overrides env vars)", default=None)
    parser.add_argument("--timeout", help="Connection timeout (seconds)", type=int, default=5)
    args = parser.parse_args(argv)

    dsn = (
        args.dsn
        or os.getenv("DATABASE_URL")
        or os.getenv("POSTGRES_DSN")
        or os.getenv("POSTGRES_URL")
        or os.getenv("DB_DSN")
    )

    if not dsn:
        print("No DSN provided. Set DATABASE_URL or pass --dsn.")
        return 2

    print("Testing DB connection...")
    print(f"DSN summary: {dsn[:120]}{'...' if len(dsn) > 120 else ''}")

    tried = []
    # Primary: try psycopg2 if available
    ok = False
    tried.append("psycopg2")
    ok = try_psycopg2(dsn, args.timeout)

    # Fallback: try SQLAlchemy
    if not ok:
        tried.append("sqlalchemy")
        ok = try_sqlalchemy(dsn, args.timeout)

    if ok:
        print("SUCCESS: able to connect to database")
        return 0

    print("FAIL: unable to connect (tried: {})".format(", ".join(tried)))
    print("To install helpful packages run: pip install psycopg2-binary sqlalchemy python-dotenv")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
