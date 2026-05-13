from uuid import UUID

from fastapi import APIRouter, Query, status

from shared.responses.success import SuccessResponse

from .schemas import EventCreate, EventResponse, EventUpdate, RoomResponse
from .services import EventService

router = APIRouter(prefix="/meeting-rooms", tags=["meeting-rooms"])


@router.get("", response_model=SuccessResponse[list[RoomResponse]])
async def list_meeting_rooms() -> SuccessResponse[list[RoomResponse]]:
	return SuccessResponse(success=True, data=EventService.list_rooms())


@router.get("/events", response_model=SuccessResponse[list[EventResponse]])
async def list_events(
	skip: int = Query(0, ge=0),
	limit: int = Query(100, ge=1, le=200),
) -> SuccessResponse[list[EventResponse]]:
	return SuccessResponse(
		success=True,
		data=EventService.list_events(skip=skip, limit=limit),
	)


@router.post(
	"/events",
	response_model=SuccessResponse[EventResponse],
	status_code=status.HTTP_201_CREATED,
)
async def create_event(
	payload: EventCreate,
) -> SuccessResponse[EventResponse]:
	event = EventService.create_event(payload)
	return SuccessResponse(
		success=True,
		message="Event created",
		data=event,
	)


@router.get(
	"/events/{event_id}",
	response_model=SuccessResponse[EventResponse],
)
async def get_event(event_id: UUID) -> SuccessResponse[EventResponse]:
	return SuccessResponse(
		success=True,
		data=EventService.get_event(event_id),
	)


@router.patch(
	"/events/{event_id}",
	response_model=SuccessResponse[EventResponse],
)
async def update_event(
	event_id: UUID,
	payload: EventUpdate,
) -> SuccessResponse[EventResponse]:
	event = EventService.update_event(event_id, payload)
	return SuccessResponse(
		success=True,
		message="Event updated",
		data=event,
	)


@router.delete(
	"/events/{event_id}",
	response_model=SuccessResponse[dict],
)
async def delete_event(event_id: UUID) -> SuccessResponse[dict]:
	EventService.delete_event(event_id)
	return SuccessResponse(
		success=True,
		message="Event deleted",
		data={},
	)
