from __future__ import annotations

from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from shared.database.models.employees import Employee
from shared.database.models.departments import Department
from shared.exceptions import ValidationError


class EmployeeRepository:
	"""Repository for employee database operations"""

	@staticmethod
	def get_all_employees(session: Session, skip: int = 0, limit: int = 100) -> List[Employee]:
		"""Get all active employees with pagination"""
		return (
			session.query(Employee)
			.options(joinedload(Employee.department))
			.filter(Employee.is_active == True)
			.offset(skip)
			.limit(limit)
			.all()
		)

	@staticmethod
	def get_all_employees_including_inactive(session: Session, skip: int = 0, limit: int = 100) -> List[Employee]:
		"""Get all employees (active and inactive) with pagination"""
		return (
			session.query(Employee)
			.options(joinedload(Employee.department))
			.offset(skip)
			.limit(limit)
			.all()
		)

	@staticmethod
	def get_employee_by_id(session: Session, employee_id: UUID) -> Optional[Employee]:
		"""Get employee by ID"""
		return (
			session.query(Employee)
			.options(joinedload(Employee.department))
			.filter(Employee.id == employee_id)
			.first()
		)

	@staticmethod
	def get_employee_by_code(session: Session, employee_code: str) -> Optional[Employee]:
		"""Get employee by employee code"""
		return (
			session.query(Employee)
			.options(joinedload(Employee.department))
			.filter(Employee.employee_code == employee_code)
			.first()
		)

	@staticmethod
	def get_employee_by_email(session: Session, email: str) -> Optional[Employee]:
		"""Get employee by email"""
		return (
			session.query(Employee)
			.options(joinedload(Employee.department))
			.filter(Employee.email == email)
			.first()
		)

	@staticmethod
	def get_all_employee_full_names(session: Session) -> List[Employee]:
		"""Get all active employees with only essential fields"""
		return (
			session.query(Employee)
			.filter(Employee.is_active == True)
			.order_by(Employee.full_name.asc())
			.all()
		)

	@staticmethod
	def create_employee(
		session: Session,
		employee_code: str,
		full_name: str,
		department_id: UUID,
		email: Optional[str] = None,
		phone: Optional[str] = None,
		position: Optional[str] = None,
	) -> Employee:
		"""Create a new employee"""
		# Check if employee_code already exists
		existing = session.query(Employee).filter(Employee.employee_code == employee_code).first()
		if existing:
			raise ValidationError(f"Employee code '{employee_code}' already exists")

		# Check if email already exists (if provided)
		if email:
			existing_email = session.query(Employee).filter(Employee.email == email).first()
			if existing_email:
				raise ValidationError(f"Email '{email}' already exists")

		# Check if department exists
		department = session.query(Department).filter(Department.id == department_id).first()
		if not department:
			raise ValidationError(f"Department '{department_id}' not found")

		employee = Employee(
			employee_code=employee_code,
			full_name=full_name,
			email=email,
			phone=phone,
			department_id=department_id,
			position=position,
			is_active=True,
		)
		session.add(employee)
		session.commit()
		session.refresh(employee)
		return employee

	@staticmethod
	def update_employee(
		session: Session,
		employee_id: UUID,
		full_name: Optional[str] = None,
		email: Optional[str] = None,
		phone: Optional[str] = None,
		department_id: Optional[UUID] = None,
		position: Optional[str] = None,
	) -> Optional[Employee]:
		"""Update employee information"""
		employee = session.query(Employee).filter(Employee.id == employee_id).first()
		if not employee:
			raise ValidationError(f"Employee '{employee_id}' not found")

		# Check if email already exists (if provided and different)
		if email and email != employee.email:
			existing_email = session.query(Employee).filter(Employee.email == email).first()
			if existing_email:
				raise ValidationError(f"Email '{email}' already exists")

		# Check if department exists (if provided)
		if department_id and department_id != employee.department_id:
			department = session.query(Department).filter(Department.id == department_id).first()
			if not department:
				raise ValidationError(f"Department '{department_id}' not found")

		if full_name is not None:
			employee.full_name = full_name
		if email is not None:
			employee.email = email
		if phone is not None:
			employee.phone = phone
		if department_id is not None:
			employee.department_id = department_id
		if position is not None:
			employee.position = position

		session.commit()
		session.refresh(employee)
		return employee

	@staticmethod
	def update_avatar_url(session: Session, employee_id: UUID, avatar_url: str) -> Optional[Employee]:
		"""Update employee avatar URL"""
		employee = session.query(Employee).filter(Employee.id == employee_id).first()
		if not employee:
			raise ValidationError(f"Employee '{employee_id}' not found")

		employee.avatar_url = avatar_url
		session.commit()
		session.refresh(employee)
		return employee

	@staticmethod
	def update_employee_status(session: Session, employee_id: UUID, is_active: bool) -> Optional[Employee]:
		"""Update employee active/inactive status (soft delete - data preserved)"""
		employee = session.query(Employee).filter(Employee.id == employee_id).first()
		if not employee:
			raise ValidationError(f"Employee '{employee_id}' not found")

		employee.is_active = is_active
		session.commit()
		session.refresh(employee)
		return employee