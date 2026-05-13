from typing import Generator

from sqlalchemy.orm import sessionmaker, Session

from ..config.environment import load_environment
from .connection import get_database_engine

load_environment()
engine = get_database_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    Dependency for getting a database session.
    Used with FastAPI's Depends() for automatic session injection.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


__all__ = ["SessionLocal", "get_db", "engine"]