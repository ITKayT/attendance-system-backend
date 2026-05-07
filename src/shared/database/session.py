"""Database session management"""
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy import create_engine
from typing import Generator

# This should be configured from settings
DATABASE_URL = "sqlite:///./test.db"  # Replace with actual database URL

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db_session() -> Generator[Session, None, None]:
    """Get database session dependency"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()