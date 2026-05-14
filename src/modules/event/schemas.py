"""
Pydantic schemas for Event module.
Define request/response shapes for event endpoints.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class EventCreate(BaseModel):
    """
    Request body for creating a new event.
    employee_ids: list of employees to assign to this event (can be empty).
    """
    event_code: str
    title: str
    event_type: str  # "meeting" or "event"
    start_at: datetime
    end_at: datetime
    room_id: Optional[str] = None
    employee_ids: list[UUID] = []


class EventResponse(BaseModel):
    """
    Response shape for a single event.
    """
    id: UUID
    event_code: str
    title: str
    event_type: str
    start_at: datetime
    end_at: datetime
    room_id: Optional[str]
    total_employees: int = 0

    class Config:
        from_attributes = True


class EventListResponse(BaseModel):
    """
    Response for list of events.
    """
    items: list[EventResponse]
    total: int


class EventDeleteResponse(BaseModel):
    """
    Response after deleting one event.
    """
    event_id: UUID
    deleted_attendance_records: int


class AssignResult(BaseModel):
    """
    Response after assigning employees to an event.
    """
    event_id: UUID
    assigned_count: int
    total_employees: int


class UpdateEmployeeListRequest(BaseModel):
    """
    Request to update the employee list for an event.
    Contains the final list of employee_ids that should be in the event.
    """
    employee_ids: list[UUID]


class UpdateEmployeeListResponse(BaseModel):
    """
    Result after updating employee list.
    Shows what was added, removed, and what could not be removed.
    """
    event_id: UUID
    added: list[UUID]
    removed: list[UUID]
    kept_due_to_checkin: list[UUID]
    total_employees: int
