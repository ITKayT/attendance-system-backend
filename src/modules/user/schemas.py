from __future__ import annotations

from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DepartmentSchema(BaseModel):
	"""Department information"""
	model_config = ConfigDict(from_attributes=True)

	id: UUID = Field(..., description="Department ID")
	name: str = Field(..., description="Department name")
	description: Optional[str] = Field(None, description="Department description")


class EmployeeCreateRequest(BaseModel):
	"""Request schema for creating a new employee"""
	employee_code: str = Field(..., min_length=1, max_length=50, description="Unique employee code")
	full_name: str = Field(..., min_length=1, max_length=100, description="Full name")
	email: Optional[EmailStr] = Field(None, description="Email address")
	phone: Optional[str] = Field(None, max_length=20, description="Phone number")
	department_id: UUID = Field(..., description="Department ID (UUID)")
	position: Optional[str] = Field(None, max_length=100, description="Job position")


class EmployeeUpdateRequest(BaseModel):
	"""Request schema for updating employee information"""
	full_name: Optional[str] = Field(None, min_length=1, max_length=100, description="Full name")
	email: Optional[EmailStr] = Field(None, description="Email address")
	phone: Optional[str] = Field(None, max_length=20, description="Phone number")
	department_id: Optional[UUID] = Field(None, description="Department ID (UUID)")
	position: Optional[str] = Field(None, max_length=100, description="Job position")


class EmployeeStatusUpdateRequest(BaseModel):
	"""Request schema for updating employee status (is_active)"""
	is_active: bool = Field(..., description="Active status")


class EmployeeResponse(BaseModel):
	"""Response schema for employee details"""
	model_config = ConfigDict(from_attributes=True)

	id: UUID = Field(..., description="Employee ID")
	employee_code: str = Field(..., description="Unique employee code")
	full_name: str = Field(..., description="Full name")
	email: Optional[str] = Field(None, description="Email address")
	phone: Optional[str] = Field(None, description="Phone number")
	department: Optional[DepartmentSchema] = Field(None, description="Department info")
	position: Optional[str] = Field(None, description="Job position")
	avatar_url: Optional[str] = Field(None, description="Avatar URL")
	is_active: bool = Field(default=True, description="Active status")
	object_id: Optional[str] = Field(None, description="Object ID for recognition")


class EmployeeListResponse(BaseModel):
	"""Response schema for employee list"""
	model_config = ConfigDict(from_attributes=True)

	id: UUID = Field(..., description="Employee ID")
	employee_code: str = Field(..., description="Unique employee code")
	full_name: str = Field(..., description="Full name")
	email: Optional[str] = Field(None, description="Email address")
	position: Optional[str] = Field(None, description="Job position")
	avatar_url: Optional[str] = Field(None, description="Avatar URL")
	is_active: bool = Field(default=True, description="Active status")


class EmployeeFullNameResponse(BaseModel):
	"""Response schema for employee full names"""
	model_config = ConfigDict(from_attributes=True)

	id: UUID = Field(..., description="Employee ID")
	employee_code: str = Field(..., description="Unique employee code")
	full_name: str = Field(..., description="Full name")
