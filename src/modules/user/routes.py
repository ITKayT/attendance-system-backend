from fastapi import APIRouter

from shared.responses.success import SuccessResponse

router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("", response_model=SuccessResponse[list[dict]])
async def list_employees() -> SuccessResponse[list[dict]]:
	return SuccessResponse(success=True, data=[])


@router.get("/{employee_id}", response_model=SuccessResponse[dict])
async def get_employee(employee_id: str) -> SuccessResponse[dict]:
	return SuccessResponse(success=True, data={"employee_id": employee_id})