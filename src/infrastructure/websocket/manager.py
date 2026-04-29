from __future__ import annotations

import asyncio
from typing import List

from fastapi import WebSocket


class ConnectionManager:
	def __init__(self) -> None:
		self._connections: List[WebSocket] = []
		self._lock = asyncio.Lock()

	async def connect(self, websocket: WebSocket) -> None:
		await websocket.accept()
		async with self._lock:
			self._connections.append(websocket)

	async def disconnect(self, websocket: WebSocket) -> None:
		async with self._lock:
			if websocket in self._connections:
				self._connections.remove(websocket)

	async def broadcast_json(self, payload: dict) -> None:
		async with self._lock:
			connections = list(self._connections)

		for connection in connections:
			await connection.send_json(payload)


websocket_manager = ConnectionManager()