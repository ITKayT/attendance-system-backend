import os
from typing import Optional


class DatabaseConfig:

    @classmethod
    def get_dsn(cls) -> str:
        dsn = (
            os.getenv("DATABASE_URL")
            or os.getenv("POSTGRES_DSN")
            or os.getenv("POSTGRES_URL")
            or os.getenv("DB_DSN")
        )
        
        if not dsn:
            raise ValueError(
                "No database DSN found. Set one of: DATABASE_URL, POSTGRES_DSN, "
                "POSTGRES_URL, or DB_DSN environment variables."
            )
        return dsn

    @classmethod
    def get_connection_timeout(cls, default: int = 5) -> int:
        timeout_str = os.getenv("DATABASE_CONNECTION_TIMEOUT")
        if timeout_str:
            try:
                return int(timeout_str)
            except ValueError:
                return default
        return default

    @classmethod
    def validate(cls) -> bool:
        try:
            cls.get_dsn()
            return True
        except ValueError:
            return False