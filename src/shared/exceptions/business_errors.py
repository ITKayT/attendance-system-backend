from .base import BaseCustomException


class BusinessError(BaseCustomException):
	def __init__(self, message: str, error_code: str, status_code: int = 400) -> None:
		super().__init__(
			message=message,
			error_code=error_code,
			status_code=status_code,
		)


class AttendanceError(BusinessError):
	def __init__(self, message: str, error_code: str) -> None:
		super().__init__(message=message, error_code=error_code)


class RecognitionError(BusinessError):
	def __init__(self, message: str, error_code: str) -> None:
		super().__init__(message=message, error_code=error_code)


class ConfigurationError(BusinessError):
	def __init__(self, message: str, error_code: str) -> None:
		super().__init__(message=message, error_code=error_code, status_code=500)