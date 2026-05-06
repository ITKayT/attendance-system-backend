import uuid

from sqlalchemy import Boolean, Column, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import text

from ..base import Base

class EmployeeSample(Base):
    __tablename__ = "employee_samples"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    image_url = Column(Text, nullable=False)
    is_processed = Column(Boolean, server_default=text("false"))
