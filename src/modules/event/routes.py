"""
Event API endpoints.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from shared.database.session import get_db
from shared.responses.success import SuccessResponse

from .schemas import (
    AssignResult,
    EventCreate,
    EventDeleteResponse,
    EventResponse,
    EventListResponse,
    UpdateEmployeeListRequest,
    UpdateEmployeeListResponse,
)
from .services import EventService

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=SuccessResponse[EventResponse])
async def create_event(
    data: EventCreate,
    session: Session = Depends(get_db),
):
    """
    Create a new event and assign employees to it.
    """
    result = EventService.create_event_with_employees(
        session=session,
        event_code=data.event_code,
        title=data.title,
        event_type=data.event_type,
        start_at=data.start_at,
        end_at=data.end_at,
        room_id=data.room_id,
        employee_ids=data.employee_ids,
    )
    return SuccessResponse(success=True, data=result)


@router.get("", response_model=SuccessResponse[EventListResponse])
async def list_events(
    session: Session = Depends(get_db),
):
    """
    Get all events.
    """
    items = EventService.get_all_events(session)
    return SuccessResponse(
        success=True,
        data=EventListResponse(items=items, total=len(items)),
    )


@router.get("/{event_id}", response_model=SuccessResponse[EventResponse])
async def get_event(
    event_id: str,
    session: Session = Depends(get_db),
):
    """
    Get detail of one event.
    """
    from uuid import UUID
    result = EventService.get_event_detail(session, UUID(event_id))
    return SuccessResponse(success=True, data=result)


@router.delete("/{event_id}", response_model=SuccessResponse[EventDeleteResponse])
async def delete_event(
    event_id: str,
    session: Session = Depends(get_db),
):
    """
    Delete one event and its attendance records.
    """
    from uuid import UUID
    result = EventService.delete_event(session, UUID(event_id))
    return SuccessResponse(success=True, data=result)


@router.put(
    "/{event_id}/employees",
    response_model=SuccessResponse[UpdateEmployeeListResponse],
)
async def update_event_employees(
    event_id: str,
    data: UpdateEmployeeListRequest,
    session: Session = Depends(get_db),
):
    """
    Update the list of employees assigned to an event.
    Only removes employees that have NOT checked in yet.
    """
    from uuid import UUID
    result = EventService.update_employee_list(
        session=session,
        event_id=UUID(event_id),
        new_employee_ids=data.employee_ids,
    )
    return SuccessResponse(success=True, data=result)
