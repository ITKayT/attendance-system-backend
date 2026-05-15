import uuid

from sqlalchemy import Column, DateTime, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import text

from ..base import Base

class UnknownFace(Base):
    __tablename__ = "unknown_faces"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    captured_image_url = Column(Text)
    object_id = Column(UUID(as_uuid=True))
    appearance_count = Column(Integer, server_default=text("1"))
    first_seen_at = Column(DateTime)
    last_seen_at = Column(DateTime)
