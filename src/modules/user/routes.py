from fastapi import APIRouter

from shared.responses.success import SuccessResponse

from .services import EmployeeService

router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("", response_model=SuccessResponse[list[dict]])
async def list_employees() -> SuccessResponse[list[dict]]:
	return SuccessResponse(success=True, data=[])


@router.get("/full-names", response_model=SuccessResponse[list[dict]])
async def list_employee_full_names() -> SuccessResponse[list[dict]]:
	data = EmployeeService.get_employee_full_names()
	return SuccessResponse(success=True, data=data)


@router.get("/{employee_id}", response_model=SuccessResponse[dict])
async def get_employee(employee_id: str) -> SuccessResponse[dict]:
	return SuccessResponse(success=True, data={"employee_id": employee_id})