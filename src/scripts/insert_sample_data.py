from __future__ import annotations

import argparse
import sys
from pathlib import Path
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import sessionmaker

script_dir = Path(__file__).resolve().parent
code_root = script_dir.parent
sys.path.insert(0, str(code_root))

from shared.config.environment import load_environment
from shared.database.connection import get_database_engine
from shared.database.models.accounts import AdminAccount
from shared.database.models.departments import Department
from shared.database.models.employees import Employee
from shared.database.models.events import AttendanceEvent


def get_or_create_department(session, name: str, description: str | None) -> Department:
    department = (
        session.query(Department).filter(Department.name == name).one_or_none()
    )
    if department:
        return department

    department = Department(name=name, description=description)
    session.add(department)
    session.flush()
    return department


def get_or_create_account(
    session, username: str, role: str, password_hash: str
) -> AdminAccount:
    account = (
        session.query(AdminAccount)
        .filter(AdminAccount.username == username)
        .one_or_none()
    )
    if account:
        return account

    account = AdminAccount(
        username=username,
        password_hash=password_hash,
        role=role,
    )
    session.add(account)
    session.flush()
    return account


def get_or_create_employee(
    session,
    employee_code: str,
    full_name: str,
    email: str,
    department_id,
    account_id,
) -> Employee:
    employee = (
        session.query(Employee)
        .filter(Employee.employee_code == employee_code)
        .one_or_none()
    )
    if employee:
        return employee

    employee = Employee(
        employee_code=employee_code,
        full_name=full_name,
        email=email,
        department_id=department_id,
        account_id=account_id,
        position="Example",
        phone="000-000-0000",
    )
    session.add(employee)
    session.flush()
    return employee


def get_or_create_meeting(
    session,
    event_code: str,
    title: str,
    start_at: datetime,
    end_at: datetime,
    room_id: UUID,
) -> AttendanceEvent:
    meeting = (
        session.query(AttendanceEvent)
        .filter(AttendanceEvent.event_code == event_code)
        .one_or_none()
    )
    if meeting:
        return meeting

    meeting = AttendanceEvent(
        event_code=event_code,
        title=title,
        event_type="meeting",
        start_at=start_at,
        end_at=end_at,
        room_id=room_id,
    )
    session.add(meeting)
    session.flush()
    return meeting


def insert_example_data() -> None:
    load_environment()
    engine = get_database_engine()
    SessionLocal = sessionmaker(bind=engine)

    with SessionLocal() as session:
        department = get_or_create_department(
            session,
            name="Example Department",
            description="Sample department for role accounts",
        )

        accounts_data = [
            ("superadmin", "SuperAdmin", "Super Admin"),
            ("manager", "Manager", "Manager"),
            ("employee", "employee", "Employee"),
        ]

        for index, (username, role, title) in enumerate(accounts_data, start=1):
            account = get_or_create_account(
                session,
                username=username,
                role=role,
                password_hash="123456",
            )

            get_or_create_employee(
                session,
                employee_code=f"EMP-{index:03d}",
                full_name=f"{title} Example",
                email=f"{username}@example.com",
                department_id=department.id,
                account_id=account.id,
            )

        base_start = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
        meeting_rooms = [
            UUID("11111111-1111-1111-1111-111111111111"),
            UUID("22222222-2222-2222-2222-222222222222"),
        ]
        meetings_data = [
            (
                "MTG-001",
                "Daily Engineering Standup",
                base_start,
                base_start + timedelta(minutes=30),
                meeting_rooms[0],
            ),
            (
                "MTG-002",
                "Attendance System Planning",
                base_start + timedelta(hours=2),
                base_start + timedelta(hours=3),
                meeting_rooms[0],
            ),
            (
                "MTG-003",
                "Operations Review",
                base_start + timedelta(days=1, hours=1),
                base_start + timedelta(days=1, hours=2),
                meeting_rooms[1],
            ),
        ]

        for event_code, title, start_at, end_at, room_id in meetings_data:
            get_or_create_meeting(
                session=session,
                event_code=event_code,
                title=title,
                start_at=start_at,
                end_at=end_at,
                room_id=room_id,
            )

        session.commit()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Insert example accounts, employees, and departments",
    )
    _ = parser.parse_args(argv)

    insert_example_data()
    print("Inserted example department, employees, accounts, and meetings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
