from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List
from uuid import uuid4

from infrastructure.websocket.handlers import publish_recognition_update

from .schemas import AIIngestionRequest


class RecognitionService:
	_results: List[Dict] = []
	_max_results = 200

	@classmethod
	def ingest(cls, payload: AIIngestionRequest) -> Dict:
		event_id = payload.event_id or uuid4().hex
		stored_at = datetime.now(tz=timezone.utc).isoformat()

		stored_payload = payload.dict()
		stored_payload["event_id"] = event_id
		stored_payload["stored_at"] = stored_at

		cls._results.append(stored_payload)
		if len(cls._results) > cls._max_results:
			cls._results = cls._results[-cls._max_results :]

		publish_recognition_update(stored_payload)

		return {
			"event_id": event_id,
			"stored_at": stored_at,
			"stored_count": len(cls._results),
		}

	@classmethod
	def list_results(cls, limit: int = 50) -> List[Dict]:
		return list(reversed(cls._results[-limit:]))