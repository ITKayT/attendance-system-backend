from fastapi import APIRouter

from shared.responses.success import SuccessResponse

router = APIRouter(prefix="/attendance", tags=["attendance"])


@router.get("/history", response_model=SuccessResponse[list[dict]])
async def get_history() -> SuccessResponse[list[dict]]:
	return SuccessResponse(success=True, data=[])


@router.get("/stats", response_model=SuccessResponse[dict])
async def get_stats() -> SuccessResponse[dict]:
	return SuccessResponse(success=True, data={})