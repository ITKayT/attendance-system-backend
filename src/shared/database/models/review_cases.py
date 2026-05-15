import uuid

from sqlalchemy import Column, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import text

from ..base import Base
from ..enums import ReviewStatus


class ReviewCase(Base):
    __tablename__ = "review_cases"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recognition_log_id = Column(
        UUID(as_uuid=True), ForeignKey("recognition_log.id"), nullable=False
    )
    status = Column(ReviewStatus, server_default=text("'pending'"))
    assigned_admin_id = Column(
        UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False
    )
    note = Column(Text)
