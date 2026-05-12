from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from shared.database.models.events import AttendanceEvent

from .schemas import MeetingCreate, MeetingUpdate


class MeetingRepository:
	def __init__(self, session: Session) -> None:
		self.session = session

	def list_meetings(self, skip: int = 0, limit: int = 100) -> list[AttendanceEvent]:
		return (
			self.session.query(AttendanceEvent)
			.filter(AttendanceEvent.event_type == "meeting")
			.order_by(AttendanceEvent.start_at.desc())
			.offset(skip)
			.limit(limit)
			.all()
		)

	def get_meeting(self, meeting_id: UUID) -> Optional[AttendanceEvent]:
		return (
			self.session.query(AttendanceEvent)
			.filter(
				AttendanceEvent.id == meeting_id,
				AttendanceEvent.event_type == "meeting",
			)
			.one_or_none()
		)

	def get_by_event_code(self, event_code: str) -> Optional[AttendanceEvent]:
		return (
			self.session.query(AttendanceEvent)
			.filter(AttendanceEvent.event_code == event_code)
			.one_or_none()
		)

	def create_meeting(self, payload: MeetingCreate) -> AttendanceEvent:
		meeting = AttendanceEvent(
			event_code=payload.event_code,
			title=payload.title,
			event_type="meeting",
			start_at=payload.start_at,
			end_at=payload.end_at,
			room_id=payload.room_id,
		)
		self.session.add(meeting)
		self.session.commit()
		self.session.refresh(meeting)
		return meeting

	def update_meeting(
		self,
		meeting: AttendanceEvent,
		payload: MeetingUpdate,
	) -> AttendanceEvent:
		for field, value in payload.model_dump(exclude_unset=True).items():
			setattr(meeting, field, value)

		self.session.commit()
		self.session.refresh(meeting)
		return meeting

	def delete_meeting(self, meeting: AttendanceEvent) -> None:
		self.session.delete(meeting)
		self.session.commit()

	def list_rooms(self) -> list[tuple[UUID, int]]:
		return (
			self.session.query(
				AttendanceEvent.room_id,
				func.count(AttendanceEvent.id),
			)
			.filter(
				AttendanceEvent.event_type == "meeting",
				AttendanceEvent.room_id.isnot(None),
			)
			.group_by(AttendanceEvent.room_id)
			.order_by(AttendanceEvent.room_id.asc())
			.all()
		)