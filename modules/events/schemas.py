from datetime import datetime

from pydantic import BaseModel, Field


class EventCreateRequest(BaseModel):
    title: str = Field(min_length=1)
    description: str | None = None
    starts_at: datetime
    ends_at: datetime


class EventUpdateRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    is_active: bool | None = None


class EventResponse(BaseModel):
    id: int
    title: str
    description: str | None = None
    starts_at: datetime
    ends_at: datetime
    is_active: bool
    created_by: int
    created_at: datetime
    updated_at: datetime


class EventBasicResponse(BaseModel):
    id: int
    title: str
    starts_at: datetime
    ends_at: datetime
