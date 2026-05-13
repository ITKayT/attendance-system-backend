from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import sessionmaker

from shared.config.environment import load_environment
from shared.database.connection import get_database_engine

from .repositories import EventRepository
from .schemas import EventCreate, EventResponse, EventUpdate, RoomResponse


class EventService:
	@staticmethod
	def _get_session():
		load_environment()
		engine = get_database_engine()
		SessionLocal = sessionmaker(bind=engine)
		return SessionLocal()

	@staticmethod
	def _validate_time_range(start_at: datetime, end_at: datetime) -> None:
		if start_at >= end_at:
			raise HTTPException(
				status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
				detail="start_at must be before end_at",
			)

	@classmethod
	def list_events(cls, skip: int = 0, limit: int = 100) -> list[EventResponse]:
		with cls._get_session() as session:
			repository = EventRepository(session)
			return [
				EventResponse.model_validate(event)
				for event in repository.list_events(skip=skip, limit=limit)
			]

	@classmethod
	def get_event(cls, event_id: UUID) -> EventResponse:
		with cls._get_session() as session:
			repository = EventRepository(session)
			event = repository.get_event(event_id)
			if not event:
				raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
					detail="Event not found",
				)

			return EventResponse.model_validate(event)

	@classmethod
	def create_event(cls, payload: EventCreate) -> EventResponse:
		cls._validate_time_range(payload.start_at, payload.end_at)

		with cls._get_session() as session:
			repository = EventRepository(session)
			if payload.event_code and repository.get_by_event_code(payload.event_code):
				raise HTTPException(
					status_code=status.HTTP_409_CONFLICT,
					detail="event_code already exists",
				)

			event = repository.create_event(payload)
			return EventResponse.model_validate(event)

	@classmethod
	def update_event(
		cls,
		event_id: UUID,
		payload: EventUpdate,
	) -> EventResponse:
		with cls._get_session() as session:
			repository = EventRepository(session)
			event = repository.get_event(event_id)
			if not event:
				raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
					detail="Event not found",
				)

			start_at = payload.start_at or event.start_at
			end_at = payload.end_at or event.end_at
			cls._validate_time_range(start_at, end_at)

			if payload.event_code and payload.event_code != event.event_code:
				existing = repository.get_by_event_code(payload.event_code)
				if existing:
					raise HTTPException(
						status_code=status.HTTP_409_CONFLICT,
						detail="event_code already exists",
					)

			updated = repository.update_event(event, payload)
			return EventResponse.model_validate(updated)

	@classmethod
	def delete_event(cls, event_id: UUID) -> None:
		with cls._get_session() as session:
			repository = EventRepository(session)
			event = repository.get_event(event_id)
			if not event:
				raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
					detail="Event not found",
				)

			repository.delete_event(event)

	@classmethod
	def list_rooms(cls) -> list[RoomResponse]:
		with cls._get_session() as session:
			repository = EventRepository(session)
			return [
				RoomResponse(room_id=room_id, event_count=event_count)
				for room_id, event_count in repository.list_rooms()
			]
