from fastapi import APIRouter

from shared.responses.success import SuccessResponse

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=SuccessResponse[list[dict]])
async def list_notifications() -> SuccessResponse[list[dict]]:
	return SuccessResponse(success=True, data=[])


@router.post("/read", response_model=SuccessResponse[dict])
async def mark_notifications_read() -> SuccessResponse[dict]:
	return SuccessResponse(success=True, data={"updated": 0})