from __future__ import annotations

from fastapi import APIRouter, File, UploadFile, Query, HTTPException, status
from typing import List

from shared.responses.success import SuccessResponse, CreatedResponse
from shared.exceptions import ValidationError, BaseCustomException
from .services import EmployeeService
from .schemas import (
	EmployeeResponse,
	EmployeeListResponse,
	EmployeeFullNameResponse,
	EmployeeCreateRequest,
	EmployeeUpdateRequest,
	EmployeeStatusUpdateRequest,
)

router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("", response_model=SuccessResponse[List[EmployeeListResponse]])
async def list_employees(
	skip: int = Query(0, ge=0, description="Number of records to skip"),
	limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
	include_inactive: bool = Query(False, description="Include inactive employees"),
) -> SuccessResponse[List[EmployeeListResponse]]:
	"""
	Get list of employees with pagination.
	
	- **skip**: Offset for pagination (default: 0)
	- **limit**: Max records to return (default: 100, max: 1000)
	- **include_inactive**: Include deactivated employees (default: false)
	"""
	try:
		employees = EmployeeService.get_all_employees(skip=skip, limit=limit, include_inactive=include_inactive)
		return SuccessResponse(
			success=True,
			message="Employees retrieved successfully",
			data=employees,
		)
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/full-names", response_model=SuccessResponse[List[EmployeeFullNameResponse]])
async def list_employee_full_names() -> SuccessResponse[List[EmployeeFullNameResponse]]:
	"""
	Get list of employee full names (active only).
	
	Returns: List of employees with id, employee_code, and full_name
	"""
	try:
		employees = EmployeeService.get_employee_full_names()
		return SuccessResponse(
			success=True,
			message="Employee names retrieved successfully",
			data=employees,
		)
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{employee_id}", response_model=SuccessResponse[EmployeeResponse])
async def get_employee(employee_id: str) -> SuccessResponse[EmployeeResponse]:
	"""
	Get employee details by ID.
	
	- **employee_id**: UUID of the employee
	"""
	try:
		employee = EmployeeService.get_employee_by_id(employee_id)
		return SuccessResponse(
			success=True,
			message="Employee retrieved successfully",
			data=employee,
		)
	except ValidationError as e:
		raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("", response_model=CreatedResponse[EmployeeResponse], status_code=status.HTTP_201_CREATED)
async def create_employee(request: EmployeeCreateRequest) -> CreatedResponse[EmployeeResponse]:
	"""
	Create a new employee.
	
	Request body:
	- **employee_code**: Unique employee code (required)
	- **full_name**: Employee full name (required)
	- **email**: Email address (optional, must be unique)
	- **phone**: Phone number (optional)
	- **department_id**: Department UUID (required)
	- **position**: Job position (optional)
	"""
	try:
		employee = EmployeeService.create_employee(request)
		return CreatedResponse(
			success=True,
			message="Employee created successfully",
			data=employee,
			created_id=str(employee.id),
		)
	except ValidationError as e:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.patch("/{employee_id}", response_model=SuccessResponse[EmployeeResponse])
async def update_employee(
	employee_id: str, request: EmployeeUpdateRequest
) -> SuccessResponse[EmployeeResponse]:
	"""
	Update employee information (partial update).
	
	- **employee_id**: UUID of the employee
	
	Request body (all fields optional):
	- **full_name**: Employee full name
	- **email**: Email address (must be unique if provided)
	- **phone**: Phone number
	- **department_id**: Department UUID
	- **position**: Job position
	"""
	try:
		employee = EmployeeService.update_employee(employee_id, request)
		return SuccessResponse(
			success=True,
			message="Employee updated successfully",
			data=employee,
		)
	except ValidationError as e:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/{employee_id}/avatar", response_model=SuccessResponse[EmployeeResponse], status_code=status.HTTP_200_OK)
async def upload_avatar(employee_id: str, file: UploadFile = File(...)) -> SuccessResponse[EmployeeResponse]:
	"""
	Upload/update employee avatar.
	
	- **employee_id**: UUID of the employee
	- **file**: Image file (multipart/form-data)
	
	Supported formats: jpg, jpeg, png, gif
	Max file size: 5MB (enforced by client/nginx)
	"""
	try:
		# Validate file type
		allowed_types = ["image/jpeg", "image/png", "image/gif"]
		if file.content_type not in allowed_types:
			raise ValidationError(f"Unsupported file type. Allowed: {', '.join(allowed_types)}")

		# Read file content (in production, use storage client like S3)
		content = await file.read()
		if len(content) == 0:
			raise ValidationError("Uploaded file is empty")

		# TODO: Upload to S3 or local storage
		# For now, use a placeholder URL
		avatar_url = f"/avatars/{employee_id}/{file.filename}"

		employee = EmployeeService.update_avatar(employee_id, avatar_url)
		return SuccessResponse(
			success=True,
			message="Avatar uploaded successfully",
			data=employee,
		)
	except ValidationError as e:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.patch("/{employee_id}/status", response_model=SuccessResponse[EmployeeResponse])
async def update_employee_status(
	employee_id: str, request: EmployeeStatusUpdateRequest
) -> SuccessResponse[EmployeeResponse]:
	"""
	Update employee active/inactive status (soft delete - data is preserved).
	
	- **employee_id**: UUID of the employee
	
	Request body:
	- **is_active**: Boolean flag (true for active, false for inactive)
	
	Note: This is a soft delete operation. Employee data is retained in the database.
	Set is_active to false to deactivate employee, true to reactivate.
	"""
	try:
		employee = EmployeeService.update_employee_status(employee_id, request.is_active)
		status_text = "activated" if request.is_active else "deactivated"
		return SuccessResponse(
			success=True,
			message=f"Employee {status_text} successfully",
			data=employee,
		)
	except ValidationError as e:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
	except Exception as e:
		raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))