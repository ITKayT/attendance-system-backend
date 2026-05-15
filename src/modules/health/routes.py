from fastapi import APIRouter

from shared.responses.success import SuccessResponse

from .services import HealthService

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=SuccessResponse[dict])
async def health_check() -> SuccessResponse[dict]:
	return SuccessResponse(success=True, data=HealthService.get_status())
