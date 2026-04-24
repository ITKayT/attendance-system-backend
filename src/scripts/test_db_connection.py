from __future__ import annotations

import argparse
import sys
from pathlib import Path
from dotenv import load_dotenv

src_path = Path(__file__).parent.parent
sys.path.insert(0, str(src_path))

load_dotenv()

from shared.config.database import DatabaseConfig


def try_psycopg2(dsn: str, timeout: int) -> bool:
    try:
        import psycopg2

        conn = psycopg2.connect(dsn, connect_timeout=int(timeout))
        conn.close()
        print("✓ Connected using psycopg2")
        return True
    except Exception as exc:  
        print(f"✗ psycopg2 connection failed: {exc}")
        return False


def try_sqlalchemy(dsn: str, timeout: int) -> bool:
    """Try to connect using SQLAlchemy."""
    try:
        from sqlalchemy import create_engine

        engine = create_engine(dsn, connect_args={"connect_timeout": int(timeout)})
        conn = engine.connect()
        conn.close()
        print("✓ Connected using SQLAlchemy")
        return True
    except Exception as exc:
        print(f"✗ SQLAlchemy connection failed: {exc}")
        return False

def main(argv: list[str] | None = None) -> int:

    parser = argparse.ArgumentParser(
        description="Test a PostgreSQL database connection using configuration from .env"
    )
    parser.add_argument(
        "--dsn",
        help="Database DSN/URL (overrides env vars)",
        default=None,
    )
    parser.add_argument(
        "--timeout",
        help="Connection timeout in seconds",
        type=int,
        default=None,
    )
    args = parser.parse_args(argv)

    try:
        dsn = args.dsn or DatabaseConfig.get_dsn()
    except ValueError as e:
        print(f"✗ Configuration error: {e}")
        return 2

    timeout = args.timeout or DatabaseConfig.get_connection_timeout()

    print("Testing DB connection...")
    print(f"DSN summary: {dsn[:120]}{'...' if len(dsn) > 120 else ''}")
    print(f"Timeout: {timeout}s\n")

    tried = []
    ok = False

    tried.append("psycopg2")
    ok = try_psycopg2(dsn, timeout)

    if not ok:
        tried.append("sqlalchemy")
        ok = try_sqlalchemy(dsn, timeout)

    print()
    if ok:
        print("✓ SUCCESS: able to connect to database")
        return 0

    print(f"✗ FAIL: unable to connect (tried: {', '.join(tried)})")
    print("\nTo install helpful packages run:")
    print("  pip install psycopg2-binary sqlalchemy python-dotenv")
    return 1

if __name__ == "__main__":
    raise SystemExit(main())