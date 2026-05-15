import uuid

from sqlalchemy import Boolean, Column, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import text

from ..base import Base

class Employee(Base):
    __tablename__ = "employees"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_code = Column(String(50), unique=True, nullable=False)
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True)
    phone = Column(String(20))
    department_id = Column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False
    )
    position = Column(String(100))
    avatar_url = Column(Text)
    object_id = Column(UUID(as_uuid=True), unique=True)
    is_active = Column(Boolean, server_default=text("true"))
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), unique=True)

    account = relationship("AdminAccount", back_populates="employee", uselist=False)
    department = relationship("Department", uselist=False)
