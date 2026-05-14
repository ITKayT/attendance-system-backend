"""
Pydantic schemas for Attendance module.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class CheckInRequest(BaseModel):
    """
    Request to record a check-in for an employee at an event.
    All fields come from external source (API or recognition module).
    """
    employee_id: UUID
    event_id: UUID
    recognition_log_id: UUID
    check_in_at: datetime


class AttendanceResponse(BaseModel):
    """
    Response for a single attendance record.
    """
    id: UUID
    employee_id: UUID
    event_id: UUID
    recognition_log_id: Optional[UUID]
    check_in_at: Optional[datetime]
    status: Optional[str]
    note: Optional[str]

    class Config:
        from_attributes = True


class AttendanceStats(BaseModel):
    """
    Statistics for an event's attendance.
    """
    event_id: UUID
    total: int
    present: int
    late: int
    absent: int
    not_checked_in: int