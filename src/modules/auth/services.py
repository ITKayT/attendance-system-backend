import secrets
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import sessionmaker

from shared.config.environment import load_environment
from shared.database.connection import get_database_engine
from shared.database.models.accounts import AdminAccount

from .schemas import TokenData


class AuthService:
    tokens = {}

    @staticmethod
    def _normalize_role(role_value: object) -> str:
        if role_value is None:
            return ""
        return str(role_value)

    @classmethod
    def _get_session(cls):
        load_environment()
        engine = get_database_engine()
        SessionLocal = sessionmaker(bind=engine)
        return SessionLocal()

    @classmethod
    def authenticate(cls, username: str, password: str) -> Optional[TokenData]:
        with cls._get_session() as session:
            account = (
                session.query(AdminAccount)
                .filter(AdminAccount.username == username)
                .one_or_none()
            )

            if not account or not account.is_active:
                return None

            if account.password_hash != password:
                return None

            token = secrets.token_urlsafe(32)
            role_value = cls._normalize_role(account.role)
            full_name = account.employee.full_name if account.employee else None
            cls.tokens[token] = {
                "username": account.username,
                "role": role_value,
                "full_name": full_name,
                "created_at": datetime.now(),
                "expires_at": datetime.now() + timedelta(minutes=60),
            }

            return TokenData(
                username=account.username,
                role=role_value,
                token=token,
                full_name=full_name,
            )

    @classmethod
    def verify_token(cls, token: str) -> Optional[TokenData]:
        if token not in cls.tokens:
            return None

        token_data = cls.tokens[token]
        if datetime.now() > token_data["expires_at"]:
            del cls.tokens[token]
            return None

        return TokenData(
            username=token_data["username"],
            role=token_data.get("role", ""),
            token=token,
            full_name=token_data.get("full_name"),
        )

    @classmethod
    def logout(cls, token: str) -> bool:
        if token in cls.tokens:
            del cls.tokens[token]
            return True
        return False