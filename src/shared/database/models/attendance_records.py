import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from ..base import Base
from ..enums import AttendanceStatus


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False)
    event_id = Column(UUID(as_uuid=True), ForeignKey("events.id"), nullable=False)
    recognition_log_id = Column(
        UUID(as_uuid=True), ForeignKey("recognition_log.id"), nullable=True
    )
    check_in_at = Column(DateTime)
    status = Column(AttendanceStatus)
    note = Column(Text)

    # Relationships - for reading related data
    event = relationship("AttendanceEvent", lazy="joined")
