from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .base import BaseCustomException
from .validation_errors import ValidationError
from ..logging import get_logger

logger = get_logger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
	@app.exception_handler(BaseCustomException)
	async def handle_custom_exception(
		_request: Request, exc: BaseCustomException
	) -> JSONResponse:
		return JSONResponse(
			status_code=exc.status_code,
			content=exc.to_response(),
		)

	@app.exception_handler(RequestValidationError)
	async def handle_request_validation(
		_request: Request, exc: RequestValidationError
	) -> JSONResponse:
		validation_error = ValidationError(
			message="Invalid request data",
			error_code="VALIDATION_ERROR",
		)
		payload = validation_error.to_response()
		payload["details"] = {"errors": exc.errors()}

		return JSONResponse(status_code=validation_error.status_code, content=payload)

	@app.exception_handler(Exception)
	async def handle_unexpected_exception(
		_request: Request, exc: Exception
	) -> JSONResponse:
		logger.exception("Unhandled exception", exc_info=exc)
		return JSONResponse(
			status_code=500,
			content={
				"success": False,
				"error_code": "INTERNAL_SERVER_ERROR",
				"message": "Unexpected server error",
			},
		)