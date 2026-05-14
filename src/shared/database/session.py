from functools import lru_cache
from typing import Generator

from sqlalchemy.orm import Session, sessionmaker

# Ensure all required models are registered in SQLAlchemy metadata.
import shared.database.models  # noqa: F401

from .connection import get_database_engine


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker:
    """
    Create and cache a session factory.
    Only one engine and one sessionmaker are created for the whole app.
    """
    engine = get_database_engine()
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency - provide a database session per request.
    Session is automatically closed after the request finishes.
    """
    factory = get_session_factory()
    session = factory()
    try:
        yield session
    finally:
        session.close()