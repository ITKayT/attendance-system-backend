from __future__ import annotations

import os
from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import sessionmaker

from shared.config.environment import load_environment
from shared.database.connection import get_database_engine
from shared.database.models.employees import Employee
from shared.exceptions import ValidationError
from .repositories import EmployeeRepository
from .schemas import (
	EmployeeResponse,
	EmployeeListResponse,
	EmployeeFullNameResponse,
	EmployeeCreateRequest,
	EmployeeUpdateRequest,
	EmployeeStatusUpdateRequest,
)


class EmployeeService:
	"""Service layer for employee operations"""

	@staticmethod
	def _get_session():
		"""Get database session"""
		load_environment()
		engine = get_database_engine()
		SessionLocal = sessionmaker(bind=engine)
		return SessionLocal()

	@classmethod
	def get_all_employees(
		cls, skip: int = 0, limit: int = 100, include_inactive: bool = False
	) -> List[EmployeeListResponse]:
		"""Get all employees"""
		with cls._get_session() as session:
			if include_inactive:
				employees = EmployeeRepository.get_all_employees_including_inactive(session, skip, limit)
			else:
				employees = EmployeeRepository.get_all_employees(session, skip, limit)

			return [EmployeeListResponse.from_orm(emp) for emp in employees]

	@classmethod
	def get_employee_by_id(cls, employee_id: str) -> EmployeeResponse:
		"""Get employee by ID"""
		try:
			emp_id = UUID(employee_id)
		except ValueError:
			raise ValidationError(f"Invalid employee ID format: {employee_id}")

		with cls._get_session() as session:
			employee = EmployeeRepository.get_employee_by_id(session, emp_id)
			if not employee:
				raise ValidationError(f"Employee '{employee_id}' not found")
			return EmployeeResponse.from_orm(employee)

	@classmethod
	def get_employee_full_names(cls) -> List[EmployeeFullNameResponse]:
		"""Get all active employees with full names"""
		with cls._get_session() as session:
			employees = EmployeeRepository.get_all_employee_full_names(session)
			return [EmployeeFullNameResponse.from_orm(emp) for emp in employees]

	@classmethod
	def create_employee(cls, request: EmployeeCreateRequest) -> EmployeeResponse:
		"""Create a new employee"""
		# department_id is already UUID from schema validation
		department_id = request.department_id if isinstance(request.department_id, UUID) else UUID(request.department_id)

		with cls._get_session() as session:
			employee = EmployeeRepository.create_employee(
				session,
				employee_code=request.employee_code,
				full_name=request.full_name,
				email=request.email,
				phone=request.phone,
				department_id=department_id,
				position=request.position,
			)
			return EmployeeResponse.from_orm(employee)

	@classmethod
	def update_employee(cls, employee_id: str, request: EmployeeUpdateRequest) -> EmployeeResponse:
		"""Update employee information"""
		try:
			emp_id = UUID(employee_id)
		except ValueError:
			raise ValidationError(f"Invalid employee ID format: {employee_id}")

		department_id = None
		if request.department_id:
			# department_id is already UUID from schema validation
			department_id = request.department_id if isinstance(request.department_id, UUID) else UUID(request.department_id)

		with cls._get_session() as session:
			employee = EmployeeRepository.update_employee(
				session,
				employee_id=emp_id,
				full_name=request.full_name,
				email=request.email,
				phone=request.phone,
				department_id=department_id,
				position=request.position,
			)
			return EmployeeResponse.from_orm(employee)

	@classmethod
	def update_avatar(cls, employee_id: str, avatar_url: str) -> EmployeeResponse:
		"""Update employee avatar URL"""
		try:
			emp_id = UUID(employee_id)
		except ValueError:
			raise ValidationError(f"Invalid employee ID format: {employee_id}")

		with cls._get_session() as session:
			employee = EmployeeRepository.update_avatar_url(session, emp_id, avatar_url)
			return EmployeeResponse.from_orm(employee)

	@classmethod
	def update_employee_status(cls, employee_id: str, is_active: bool) -> EmployeeResponse:
		"""Update employee active/inactive status (soft delete)"""
		try:
			emp_id = UUID(employee_id)
		except ValueError:
			raise ValidationError(f"Invalid employee ID format: {employee_id}")

		with cls._get_session() as session:
			employee = EmployeeRepository.update_employee_status(session, emp_id, is_active)
			return EmployeeResponse.from_orm(employee)