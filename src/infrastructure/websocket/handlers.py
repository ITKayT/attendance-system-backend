from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from .events import WebSocketEvent
from .manager import websocket_manager


def publish_recognition_update(payload: Dict[str, Any]) -> None:
	event = WebSocketEvent(
		event_type="recognition.update",
		emitted_at=datetime.now(tz=timezone.utc),
		payload=payload,
	)
	# Fire-and-forget broadcast
	import asyncio

	async def _broadcast() -> None:
		await websocket_manager.broadcast_json(event.dict())

	try:
		loop = asyncio.get_running_loop()
		loop.create_task(_broadcast())
	except RuntimeError:
		# No running loop, skip async broadcast
		pass