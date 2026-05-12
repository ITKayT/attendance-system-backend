from uuid import UUID

from fastapi import APIRouter, Query, status

from shared.responses.success import SuccessResponse

from .schemas import MeetingCreate, MeetingResponse, MeetingUpdate, RoomResponse
from .services import MeetingService

router = APIRouter(prefix="/meeting-rooms", tags=["meeting-rooms"])


@router.get("", response_model=SuccessResponse[list[RoomResponse]])
async def list_meeting_rooms() -> SuccessResponse[list[RoomResponse]]:
	return SuccessResponse(success=True, data=MeetingService.list_rooms())


@router.get("/meetings", response_model=SuccessResponse[list[MeetingResponse]])
async def list_meetings(
	skip: int = Query(0, ge=0),
	limit: int = Query(100, ge=1, le=200),
) -> SuccessResponse[list[MeetingResponse]]:
	return SuccessResponse(
		success=True,
		data=MeetingService.list_meetings(skip=skip, limit=limit),
	)


@router.post(
	"/meetings",
	response_model=SuccessResponse[MeetingResponse],
	status_code=status.HTTP_201_CREATED,
)
async def create_meeting(
	payload: MeetingCreate,
) -> SuccessResponse[MeetingResponse]:
	meeting = MeetingService.create_meeting(payload)
	return SuccessResponse(
		success=True,
		message="Meeting created",
		data=meeting,
	)


@router.get(
	"/meetings/{meeting_id}",
	response_model=SuccessResponse[MeetingResponse],
)
async def get_meeting(meeting_id: UUID) -> SuccessResponse[MeetingResponse]:
	return SuccessResponse(
		success=True,
		data=MeetingService.get_meeting(meeting_id),
	)


@router.patch(
	"/meetings/{meeting_id}",
	response_model=SuccessResponse[MeetingResponse],
)
async def update_meeting(
	meeting_id: UUID,
	payload: MeetingUpdate,
) -> SuccessResponse[MeetingResponse]:
	meeting = MeetingService.update_meeting(meeting_id, payload)
	return SuccessResponse(
		success=True,
		message="Meeting updated",
		data=meeting,
	)


@router.delete(
	"/meetings/{meeting_id}",
	response_model=SuccessResponse[dict],
)
async def delete_meeting(meeting_id: UUID) -> SuccessResponse[dict]:
	MeetingService.delete_meeting(meeting_id)
	return SuccessResponse(
		success=True,
		message="Meeting deleted",
		data={"id": str(meeting_id)},
	)