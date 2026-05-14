"""
Database queries for Event and related AttendanceRecord operations.
All functions receive a SQLAlchemy Session as the first parameter.
"""

from uuid import UUID

from sqlalchemy.orm import Session

from shared.database.models.attendance_records import AttendanceRecord
from shared.database.models.events import AttendanceEvent


def create_event(session: Session, event_data: dict) -> AttendanceEvent:
    """
    Insert a new event into the database.
    Input: SQLAlchemy session, dict of event fields
    Returns: created AttendanceEvent object
    """
    event = AttendanceEvent(**event_data)
    session.add(event)
    session.flush()  # assign id without committing
    return event


def get_event_by_id(session: Session, event_id: UUID) -> AttendanceEvent | None:
    """
    Find one event by its id.
    Returns None if not found.
    """
    return session.query(AttendanceEvent).filter(
        AttendanceEvent.id == event_id
    ).one_or_none()


def list_events(session: Session) -> list[AttendanceEvent]:
    """
    Get all events, ordered by start time (newest first).
    """
    return session.query(AttendanceEvent).order_by(
        AttendanceEvent.start_at.desc()
    ).all()


def insert_attendance_bulk(
    session: Session,
    event_id: UUID,
    employee_ids: list[UUID],
) -> list[AttendanceRecord]:
    """
    Insert multiple attendance records at once (one per employee).
    Only employee_id and event_id are set; other fields are NULL.
    Skips employees that already have a record for this event.
    """
    # Find existing employee_ids for this event to avoid duplicates
    existing = session.query(AttendanceRecord.employee_id).filter(
        AttendanceRecord.event_id == event_id,
        AttendanceRecord.employee_id.in_(employee_ids),
    ).all()
    existing_ids = {row.employee_id for row in existing}

    records = []
    for emp_id in employee_ids:
        if emp_id in existing_ids:
            continue
        record = AttendanceRecord(
            employee_id=emp_id,
            event_id=event_id,
        )
        session.add(record)
        records.append(record)

    session.flush()
    return records


def get_attendance_by_event(
    session: Session,
    event_id: UUID,
) -> list[AttendanceRecord]:
    """
    Get all attendance records for a specific event.
    """
    return session.query(AttendanceRecord).filter(
        AttendanceRecord.event_id == event_id
    ).all()


def count_attendance_by_event(session: Session, event_id: UUID) -> int:
    """
    Count how many attendance records exist for an event.
    """
    return session.query(AttendanceRecord).filter(
        AttendanceRecord.event_id == event_id
    ).count()


def delete_attendance_records(
    session: Session,
    record_ids: list[UUID],
) -> int:
    """
    Delete attendance records by their ids.
    Returns the number of deleted rows.
    """
    if not record_ids:
        return 0
    deleted = session.query(AttendanceRecord).filter(
        AttendanceRecord.id.in_(record_ids)
    ).delete(synchronize_session=False)
    session.flush()
    return deleted


def delete_attendance_records_by_event(session: Session, event_id: UUID) -> int:
    """
    Delete all attendance records for an event.
    Returns the number of deleted rows.
    """
    deleted = session.query(AttendanceRecord).filter(
        AttendanceRecord.event_id == event_id
    ).delete(synchronize_session=False)
    session.flush()
    return deleted


def delete_event(session: Session, event_id: UUID) -> int:
    """
    Delete one event by id.
    Returns the number of deleted rows.
    """
    deleted = session.query(AttendanceEvent).filter(
        AttendanceEvent.id == event_id
    ).delete(synchronize_session=False)
    session.flush()
    return deleted
