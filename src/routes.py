from fastapi import APIRouter

from infrastructure.websocket.gateway import router as websocket_router
from modules.attendance.routes import router as attendance_router
from modules.auth.routes import router as auth_router
from modules.event.routes import router as event_router
from modules.health.routes import router as health_router
from modules.meeting.routes import router as meeting_router
from modules.notification.routes import router as notification_router
from modules.recognition.routes import router as recognition_router
from modules.user.routes import router as user_router

api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(user_router)
api_router.include_router(attendance_router)
api_router.include_router(event_router)
api_router.include_router(recognition_router)
api_router.include_router(health_router)
api_router.include_router(meeting_router)
api_router.include_router(notification_router)
api_router.include_router(websocket_router)