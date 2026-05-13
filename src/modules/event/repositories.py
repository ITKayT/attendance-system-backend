from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from shared.database.models.events import AttendanceEvent

from .schemas import EventCreate, EventUpdate


class EventRepository:
	def __init__(self, session: Session) -> None:
		self.session = session

	def list_events(self, skip: int = 0, limit: int = 100) -> list[AttendanceEvent]:
		return (
			self.session.query(AttendanceEvent)
			.filter(AttendanceEvent.event_type == "meeting")
			.order_by(AttendanceEvent.start_at.desc())
			.offset(skip)
			.limit(limit)
			.all()
		)

	def get_event(self, event_id: UUID) -> Optional[AttendanceEvent]:
		return (
			self.session.query(AttendanceEvent)
			.filter(
				AttendanceEvent.id == event_id,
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

	def create_event(self, payload: EventCreate) -> AttendanceEvent:
		event = AttendanceEvent(
			event_code=payload.event_code,
			title=payload.title,
			event_type="meeting",
			start_at=payload.start_at,
			end_at=payload.end_at,
			room_id=payload.room_id,
		)
		self.session.add(event)
		self.session.commit()
		self.session.refresh(event)
		return event

	def update_event(
		self,
		event: AttendanceEvent,
		payload: EventUpdate,
	) -> AttendanceEvent:
		for field, value in payload.model_dump(exclude_unset=True).items():
			setattr(event, field, value)

		self.session.commit()
		self.session.refresh(event)
		return event

	def delete_event(self, event: AttendanceEvent) -> None:
		self.session.delete(event)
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
