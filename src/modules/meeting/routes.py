from fastapi import APIRouter

from shared.responses.success import SuccessResponse

router = APIRouter(prefix="/meeting-rooms", tags=["meeting-rooms"])


@router.get("", response_model=SuccessResponse[list[dict]])
async def list_meeting_rooms() -> SuccessResponse[list[dict]]:
	return SuccessResponse(success=True, data=[])