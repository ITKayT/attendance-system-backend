from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import sessionmaker

from shared.config.environment import load_environment
from shared.database.connection import get_database_engine

from .repositories import MeetingRepository
from .schemas import MeetingCreate, MeetingResponse, MeetingUpdate, RoomResponse


class MeetingService:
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
	def list_meetings(cls, skip: int = 0, limit: int = 100) -> list[MeetingResponse]:
		with cls._get_session() as session:
			repository = MeetingRepository(session)
			return [
				MeetingResponse.model_validate(meeting)
				for meeting in repository.list_meetings(skip=skip, limit=limit)
			]

	@classmethod
	def get_meeting(cls, meeting_id: UUID) -> MeetingResponse:
		with cls._get_session() as session:
			repository = MeetingRepository(session)
			meeting = repository.get_meeting(meeting_id)
			if not meeting:
				raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
					detail="Meeting not found",
				)

			return MeetingResponse.model_validate(meeting)

	@classmethod
	def create_meeting(cls, payload: MeetingCreate) -> MeetingResponse:
		cls._validate_time_range(payload.start_at, payload.end_at)

		with cls._get_session() as session:
			repository = MeetingRepository(session)
			if payload.event_code and repository.get_by_event_code(payload.event_code):
				raise HTTPException(
					status_code=status.HTTP_409_CONFLICT,
					detail="event_code already exists",
				)

			meeting = repository.create_meeting(payload)
			return MeetingResponse.model_validate(meeting)

	@classmethod
	def update_meeting(
		cls,
		meeting_id: UUID,
		payload: MeetingUpdate,
	) -> MeetingResponse:
		with cls._get_session() as session:
			repository = MeetingRepository(session)
			meeting = repository.get_meeting(meeting_id)
			if not meeting:
				raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
					detail="Meeting not found",
				)

			start_at = payload.start_at or meeting.start_at
			end_at = payload.end_at or meeting.end_at
			cls._validate_time_range(start_at, end_at)

			if payload.event_code and payload.event_code != meeting.event_code:
				existing = repository.get_by_event_code(payload.event_code)
				if existing:
					raise HTTPException(
						status_code=status.HTTP_409_CONFLICT,
						detail="event_code already exists",
					)

			updated = repository.update_meeting(meeting, payload)
			return MeetingResponse.model_validate(updated)

	@classmethod
	def delete_meeting(cls, meeting_id: UUID) -> None:
		with cls._get_session() as session:
			repository = MeetingRepository(session)
			meeting = repository.get_meeting(meeting_id)
			if not meeting:
				raise HTTPException(
					status_code=status.HTTP_404_NOT_FOUND,
					detail="Meeting not found",
				)

			repository.delete_meeting(meeting)

	@classmethod
	def list_rooms(cls) -> list[RoomResponse]:
		with cls._get_session() as session:
			repository = MeetingRepository(session)
			return [
				RoomResponse(room_id=room_id, meeting_count=meeting_count)
				for room_id, meeting_count in repository.list_rooms()
			]