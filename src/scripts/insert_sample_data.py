from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sqlalchemy.orm import sessionmaker

script_dir = Path(__file__).resolve().parent
code_root = script_dir.parent
sys.path.insert(0, str(code_root))

from shared.config.environment import load_environment
from shared.database.connection import get_database_engine
from shared.database.models.accounts import AdminAccount
from shared.database.models.departments import Department
from shared.database.models.employees import Employee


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

        session.commit()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Insert example accounts, employees, and departments",
    )
    _ = parser.parse_args(argv)

    insert_example_data()
    print("Inserted example department, employees, and accounts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())