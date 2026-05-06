import uuid

from sqlalchemy import Column, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID

from ..base import Base

class SpamList(Base):
    __tablename__ = "spam_list"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    object_id = Column(UUID(as_uuid=True), unique=True)
    reason = Column(Text)
    created_at = Column(DateTime)
