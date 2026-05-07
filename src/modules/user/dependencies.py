"""User module dependencies for FastAPI"""
from fastapi import Depends
from sqlalchemy.orm import Session

from modules.user.repositories import UserRepository
from modules.user.services import UserService
from shared.database.session import get_db_session


def get_user_repository(db: Session = Depends(get_db_session)) -> UserRepository:
    """Dependency for user repository"""
    return UserRepository(db)


def get_user_service(repository: UserRepository = Depends(get_user_repository)) -> UserService:
    """Dependency for user service"""
    return UserService(repository)