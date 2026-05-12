"""
Attendance API endpoints.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from uuid import UUID

from shared.database.session import get_db
from shared.responses.success import SuccessResponse

from .schemas import (
    AttendanceResponse,
    AttendanceStats,
    CheckInRequest,
)
from .services import AttendanceService

router = APIRouter(prefix="/attendance", tags=["attendance"])


@router.post("/check-in", response_model=SuccessResponse[AttendanceResponse])
async def check_in(
    data: CheckInRequest,
    session: Session = Depends(get_db),
):
    """
    Record a check-in for an employee at an event.
    The status (present/late) is calculated automatically by comparing
    check_in_at with the event's start_at time.
    """
    result = AttendanceService.process_check_in(
        session=session,
        employee_id=data.employee_id,
        event_id=data.event_id,
        recognition_log_id=data.recognition_log_id,
        check_in_at=data.check_in_at,
    )
    return SuccessResponse(success=True, data=result)


@router.get("/history", response_model=SuccessResponse[list[AttendanceResponse]])
async def get_history(
    event_id: str = Query(..., description="Event ID to get history for"),
    session: Session = Depends(get_db),
):
    """
    Get attendance history for a specific event.
    """
    result = AttendanceService.get_history(session, UUID(event_id))
    return SuccessResponse(success=True, data=result)


@router.get("/stats", response_model=SuccessResponse[AttendanceStats])
async def get_stats(
    event_id: str = Query(..., description="Event ID to get stats for"),
    session: Session = Depends(get_db),
):
    """
    Get attendance statistics for a specific event.
    Shows total, present, late, absent, and not-checked-in counts.
    """
    result = AttendanceService.get_stats(session, UUID(event_id))
    return SuccessResponse(success=True, data=result)