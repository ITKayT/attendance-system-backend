"""
Business logic for Event module.
Handles event creation, listing, and employee assignment management.
"""

from uuid import UUID

from sqlalchemy.orm import Session

from shared.database.models.attendance_records import AttendanceRecord
from shared.exceptions.business_errors import BusinessError

from .repositories import (
    count_attendance_by_event,
    create_event,
    delete_attendance_records,
    delete_attendance_records_by_event,
    delete_event as delete_event_record,
    get_attendance_by_event,
    get_event_by_id,
    insert_attendance_bulk,
    list_events,
)


class EventService:
    """
    Handles all event-related business logic.
    Methods are static because they don't need instance state.
    """

    @staticmethod
    def create_event_with_employees(
        session: Session,
        event_code: str,
        title: str,
        event_type: str,
        start_at,
        end_at,
        room_id: str | None,
        employee_ids: list[UUID],
    ) -> dict:
        """
        Create a new event and optionally assign employees to it.
        Returns the created event as a dict.
        """
        # 1. Create event
        event = create_event(session, {
            "event_code": event_code,
            "title": title,
            "event_type": event_type,
            "start_at": start_at,
            "end_at": end_at,
            "room_id": room_id,
        })

        # 2. Assign employees if any
        assigned_count = 0
        if employee_ids:
            records = insert_attendance_bulk(session, event.id, employee_ids)
            assigned_count = len(records)

        session.commit()

        return {
            "id": event.id,
            "event_code": event.event_code,
            "title": event.title,
            "event_type": str(event.event_type) if event.event_type else "",
            "start_at": event.start_at,
            "end_at": event.end_at,
            "room_id": str(event.room_id) if event.room_id else None,
            "total_employees": assigned_count,
        }

    @staticmethod
    def get_all_events(session: Session) -> list[dict]:
        """
        Get all events with their employee count.
        """
        events = list_events(session)
        result = []
        for event in events:
            count = count_attendance_by_event(session, event.id)
            result.append({
                "id": event.id,
                "event_code": event.event_code,
                "title": event.title,
                "event_type": str(event.event_type) if event.event_type else "",
                "start_at": event.start_at,
                "end_at": event.end_at,
                "room_id": str(event.room_id) if event.room_id else None,
                "total_employees": count,
            })
        return result

    @staticmethod
    def get_event_detail(session: Session, event_id: UUID) -> dict:
        """
        Get one event by id. Raise error if not found.
        """
        event = get_event_by_id(session, event_id)
        if not event:
            raise BusinessError(
                message="Event not found",
                error_code="EVENT_NOT_FOUND",
                status_code=404,
            )

        count = count_attendance_by_event(session, event_id)
        return {
            "id": event.id,
            "event_code": event.event_code,
            "title": event.title,
            "event_type": str(event.event_type) if event.event_type else "",
            "start_at": event.start_at,
            "end_at": event.end_at,
            "room_id": str(event.room_id) if event.room_id else None,
            "total_employees": count,
        }

    @staticmethod
    def update_employee_list(
        session: Session,
        event_id: UUID,
        new_employee_ids: list[UUID],
    ) -> dict:
        """
        Update the list of employees for an event.
        - Employees in the new list but NOT in DB will be ADDED.
        - Employees in DB but NOT in the new list:
            + If they already checked in -> KEEP (cannot remove)
            + If they have NOT checked in -> REMOVE
        - Employees in both -> nothing changes.

        Returns: dict with added, removed, kept_due_to_checkin lists.
        """
        # 1. Check event exists
        event = get_event_by_id(session, event_id)
        if not event:
            raise BusinessError(
                message="Event not found",
                error_code="EVENT_NOT_FOUND",
                status_code=404,
            )

        # 2. Get current records
        current_records = get_attendance_by_event(session, event_id)
        current_emp_ids = {r.employee_id for r in current_records}

        # Build lookup: employee_id -> record
        record_map = {r.employee_id: r for r in current_records}

        new_set = set(new_employee_ids)

        # 3. Find employees to ADD (in new list but not in DB)
        to_add = new_set - current_emp_ids

        # 4. Find employees to REMOVE (in DB but not in new list)
        to_remove_all = current_emp_ids - new_set

        # Separate: checked-in vs not-checked
        to_remove_ids = []  # IDs of attendance_records to delete
        kept_due_to_checkin = []

        for emp_id in to_remove_all:
            record = record_map[emp_id]
            # If already checked in (has recognition_log_id), keep it
            if record.recognition_log_id is not None:
                kept_due_to_checkin.append(emp_id)
            else:
                to_remove_ids.append(record.id)

        # 5. Add new employees
        if to_add:
            insert_attendance_bulk(session, event_id, list(to_add))

        # 6. Remove employees that haven't checked in
        if to_remove_ids:
            delete_attendance_records(session, to_remove_ids)

        session.commit()

        total = count_attendance_by_event(session, event_id)

        return {
            "event_id": event_id,
            "added": list(to_add),
            "removed": [emp_id for emp_id in to_remove_all
                        if emp_id not in kept_due_to_checkin],
            "kept_due_to_checkin": kept_due_to_checkin,
            "total_employees": total,
        }

    @staticmethod
    def delete_event(session: Session, event_id: UUID) -> dict:
        """
        Delete an event and its related attendance records.
        """
        event = get_event_by_id(session, event_id)
        if not event:
            raise BusinessError(
                message="Event not found",
                error_code="EVENT_NOT_FOUND",
                status_code=404,
            )

        deleted_attendance_records = delete_attendance_records_by_event(
            session,
            event_id,
        )
        delete_event_record(session, event_id)
        session.commit()

        return {
            "event_id": event_id,
            "deleted_attendance_records": deleted_attendance_records,
        }
