from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
	x: float
	y: float
	width: float
	height: float


class DetectionResult(BaseModel):
	label: str
	confidence: float = Field(ge=0.0, le=1.0)
	bbox: Optional[BoundingBox] = None


class RecognitionCandidate(BaseModel):
	subject_id: Optional[str] = None
	display_name: Optional[str] = None
	confidence: float = Field(ge=0.0, le=1.0)


class RecognitionResult(BaseModel):
	detection: Optional[DetectionResult] = None
	candidates: List[RecognitionCandidate] = Field(default_factory=list)


class AIIngestionRequest(BaseModel):
	event_id: Optional[str] = None
	meeting_id: Optional[str] = None
	camera_id: Optional[str] = None
	captured_at: Optional[datetime] = None
	detections: List[DetectionResult] = Field(default_factory=list)
	recognitions: List[RecognitionResult] = Field(default_factory=list)
	raw_payload: Optional[Dict[str, Any]] = None


class AIIngestionResponse(BaseModel):
	success: bool
	message: str
	received_at: datetime
	event_id: str
	stored_count: int