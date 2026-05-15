from .base import BaseCustomException


class ValidationError(BaseCustomException):
	def __init__(self, message: str, error_code: str = "VALIDATION_ERROR") -> None:
		super().__init__(message=message, error_code=error_code, status_code=422)
