from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query

from shared.responses.success import SuccessResponse

from .dependencies import require_ai_service_key
from .schemas import AIIngestionRequest, AIIngestionResponse
from .services import RecognitionService

router = APIRouter(prefix="/recognition", tags=["recognition"])


@router.post(
	"/ingest",
	dependencies=[Depends(require_ai_service_key)],
	response_model=AIIngestionResponse,
)
async def ingest_ai_result(payload: AIIngestionRequest) -> AIIngestionResponse:
	result = RecognitionService.ingest(payload)
	return AIIngestionResponse(
		success=True,
		message="Recognition payload received",
		received_at=datetime.now(tz=timezone.utc),
		event_id=result["event_id"],
		stored_count=result["stored_count"],
	)


@router.get("/results", response_model=SuccessResponse[list[dict]])
async def list_results(
	limit: int = Query(50, ge=1, le=200)
) -> SuccessResponse[list[dict]]:
	return SuccessResponse(success=True, data=RecognitionService.list_results(limit=limit))