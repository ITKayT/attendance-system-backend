from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from shared.logging import get_logger

from .manager import websocket_manager

logger = get_logger(__name__)

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/recognition")
async def recognition_socket(websocket: WebSocket) -> None:
	await websocket_manager.connect(websocket)
	client = websocket.client
	logger.info(
		"WebSocket client connected",
		extra={"client": f"{client.host}:{client.port}" if client else None},
	)

	try:
		while True:
			await websocket.receive_text()
	except WebSocketDisconnect:
		await websocket_manager.disconnect(websocket)
		logger.info(
			"WebSocket client disconnected",
			extra={"client": f"{client.host}:{client.port}" if client else None},
		)