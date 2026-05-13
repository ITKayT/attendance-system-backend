 # Create attendance record, prevent duplicates # Create attendance record, prevent duplicates # Create attendance record, prevent duplicates"""
"""Business logic for Attendance module.
Handles check-in processing and attendance queries.
"""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from shared.database.enums import AttendanceStatus as AttendanceStatusEnum
from shared.exceptions.business_errors import AttendanceError

from .repositories import (
    find_record,
    get_history_by_event,
    get_stats_by_event,
    update_check_in,
)
from .schemas import AttendanceResponse, AttendanceStats


class AttendanceService:
    """
    Handles all attendance-related business logic.
    Methods are static - they don't need instance state.
    """

    @staticmethod
    def process_check_in(
        session: Session,
        employee_id: UUID,
        event_id: UUID,
        recognition_log_id: UUID,
        check_in_at: datetime,
    ) -> AttendanceResponse:
        """
        Process a check-in for an employee at an event.
        Compares check_in_at with event start_at to decide status:
        - check_in_at <= start_at       -> "present"
        - check_in_at > start_at        -> "late"

        Input: session, employee_id, event_id, recognition_log_id, check_in_at
        Returns: updated AttendanceResponse
        """
        # 1. Find the attendance record
        record = find_record(session, employee_id, event_id)
        if not record:
            raise AttendanceError(
                message="Attendance record not found for this employee and event",
                error_code="ATTENDANCE_RECORD_NOT_FOUND",
            )

        # 2. Determine status by comparing check_in_at with event start_at
        if not check_in_at.tzinfo:
            # Make naive datetime timezone-aware (assume UTC)
            check_in_at = check_in_at.replace(tzinfo=timezone.utc)

        event_start = record.event.start_at
        if event_start.tzinfo is None:
            event_start = event_start.replace(tzinfo=timezone.utc)

        if check_in_at <= event_start:
            status = AttendanceStatusEnum.enums[0]  # "present"
        else:
            status = AttendanceStatusEnum.enums[1]  # "late"

        # 3. Update the record
        updated = update_check_in(
            session=session,
            record=record,
            recognition_log_id=recognition_log_id,
            check_in_at=check_in_at,
            status=status,
            note=None,  # Leave blank for now
        )

        session.commit()

        return AttendanceResponse(
            id=updated.id,
            employee_id=updated.employee_id,
            event_id=updated.event_id,
            recognition_log_id=updated.recognition_log_id,
            check_in_at=updated.check_in_at,
            status=str(updated.status) if updated.status else None,
            note=updated.note,
        )

    @staticmethod
    def get_history(
        session: Session,
        event_id: UUID,
    ) -> list[AttendanceResponse]:
        """
        Get attendance history for an event.
        """
        records = get_history_by_event(session, event_id)
        return [
            AttendanceResponse(
                id=r.id,
                employee_id=r.employee_id,
                event_id=r.event_id,
                recognition_log_id=r.recognition_log_id,
                check_in_at=r.check_in_at,
                status=str(r.status) if r.status else None,
                note=r.note,
            )
            for r in records
        ]

    @staticmethod
    def get_stats(
        session: Session,
        event_id: UUID,
    ) -> AttendanceStats:
        """
        Get attendance statistics for an event.
        """
        data = get_stats_by_event(session, event_id)
        return AttendanceStats(**data)