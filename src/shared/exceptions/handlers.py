from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .base import BaseCustomException


def register_exception_handlers(app: FastAPI) -> None:
	@app.exception_handler(BaseCustomException)
	async def handle_custom_exception(
		_request: Request, exc: BaseCustomException
	) -> JSONResponse:
		return JSONResponse(
			status_code=exc.status_code,
			content=exc.to_response(),
		)