import uuid

from sqlalchemy import Column, DateTime, Float, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.sql import func

from ..base import Base


class RecognitionEvent(Base):
    __tablename__ = "recognition_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id"), nullable=False)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"))
    object_id = Column(UUID(as_uuid=True))
    qdrant_score = Column(Float)
    snapshot_url = Column(Text)
    bbox = Column(JSONB)
    captured_at = Column(DateTime, server_default=func.now())
