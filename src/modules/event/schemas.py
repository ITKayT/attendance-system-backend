from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EventBase(BaseModel):
	event_code: Optional[str] = Field(default=None, max_length=50)
	title: str = Field(min_length=1, max_length=200)
	start_at: datetime
	end_at: datetime
	room_id: Optional[UUID] = None


class EventCreate(EventBase):
	pass


class EventUpdate(BaseModel):
	event_code: Optional[str] = Field(default=None, max_length=50)
	title: Optional[str] = Field(default=None, min_length=1, max_length=200)
	start_at: Optional[datetime] = None
	end_at: Optional[datetime] = None
	room_id: Optional[UUID] = None


class EventResponse(EventBase):
	model_config = ConfigDict(from_attributes=True)

	id: UUID
	event_type: str


class RoomResponse(BaseModel):
	room_id: UUID
	event_count: int
