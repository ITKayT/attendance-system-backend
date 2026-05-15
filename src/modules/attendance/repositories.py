"""
Database queries for attendance records.
All functions receive a SQLAlchemy Session as the first parameter.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from shared.database.enums import AttendanceStatus
from shared.database.models.attendance_records import AttendanceRecord


def find_record(
    session: Session,
    employee_id: UUID,
    event_id: UUID,
) -> AttendanceRecord | None:
    """
    Find an attendance record by employee_id and event_id.
    Returns None if not found.
    """
    return session.query(AttendanceRecord).filter(
        AttendanceRecord.employee_id == employee_id,
        AttendanceRecord.event_id == event_id,
    ).one_or_none()


def update_check_in(
    session: Session,
    record: AttendanceRecord,
    recognition_log_id: UUID,
    check_in_at: datetime,
    status: AttendanceStatus,
    note: str | None = None,
) -> AttendanceRecord:
    """
    Update an existing attendance record with check-in data.
    Input: session, record object, check-in fields
    Returns: updated record
    """
    record.recognition_log_id = recognition_log_id
    record.check_in_at = check_in_at
    record.status = status
    record.note = note
    session.flush()
    return record


def get_history_by_event(
    session: Session,
    event_id: UUID,
) -> list[AttendanceRecord]:
    """
    Get all attendance records for an event, ordered by check-in time.
    """
    return session.query(AttendanceRecord).filter(
        AttendanceRecord.event_id == event_id,
    ).order_by(AttendanceRecord.check_in_at.asc()).all()


def get_stats_by_event(
    session: Session,
    event_id: UUID,
) -> dict:
    """
    Count attendance records by status for an event.
    Returns dict with total, present, late, absent, not_checked_in.
    """
    records = session.query(AttendanceRecord).filter(
        AttendanceRecord.event_id == event_id,
    ).all()

    total = len(records)
    present = 0
    late = 0
    absent = 0
    not_checked_in = 0

    for r in records:
        if r.status is None:
            not_checked_in += 1
        else:
            status_str = str(r.status)
            if status_str == "present":
                present += 1
            elif status_str == "late":
                late += 1
            elif status_str == "absent":
                absent += 1

    return {
        "event_id": event_id,
        "total": total,
        "present": present,
        "late": late,
        "absent": absent,
        "not_checked_in": not_checked_in,
    }