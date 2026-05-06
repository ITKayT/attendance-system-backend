import uuid

from sqlalchemy import Boolean, Column, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import text

from ..base import Base

class Device(Base):
    __tablename__ = "devices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_code = Column(String(50), unique=True)
    name = Column(String(100))
    location = Column(Text)
    is_active = Column(Boolean, server_default=text("true"))
