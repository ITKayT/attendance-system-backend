import uuid

from sqlalchemy import Column, DateTime, String
from sqlalchemy.dialects.postgresql import UUID

from ..base import Base
from ..enums import EventType


class AttendanceEvent(Base):
    __tablename__ = "events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_code = Column(String(50), unique=True)
    title = Column(String(200), nullable=False)
    event_type = Column(EventType)
    start_at = Column(DateTime, nullable=False)
    end_at = Column(DateTime, nullable=False)
    room_id = Column(UUID(as_uuid=True))
