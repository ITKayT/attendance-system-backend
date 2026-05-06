import uuid

from sqlalchemy import Boolean, Column, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import text

from ..base import Base
from ..enums import AdminRole


class AdminAccount(Base):
    __tablename__ = "accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(50), unique=True)
    password_hash = Column(Text, nullable=False)
    role = Column(AdminRole)
    is_active = Column(Boolean, server_default=text("true"))

    employee = relationship("Employee", back_populates="account", uselist=False)
