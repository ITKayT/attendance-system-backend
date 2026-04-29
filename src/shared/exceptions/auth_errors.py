from .base import BaseCustomException


class AuthError(BaseCustomException):
	def __init__(self, message: str, error_code: str) -> None:
		super().__init__(message=message, error_code=error_code, status_code=401)


class AuthInvalidCredentials(AuthError):
	def __init__(self) -> None:
		super().__init__(
			message="Invalid username or password",
			error_code="AUTH_INVALID_CREDENTIALS",
		)


class AuthHeaderMissing(AuthError):
	def __init__(self) -> None:
		super().__init__(
			message="Authorization header missing",
			error_code="AUTH_HEADER_MISSING",
		)


class AuthHeaderInvalidFormat(AuthError):
	def __init__(self) -> None:
		super().__init__(
			message="Invalid authorization header format",
			error_code="AUTH_HEADER_INVALID_FORMAT",
		)


class AuthInvalidToken(AuthError):
	def __init__(self) -> None:
		super().__init__(
			message="Invalid or expired token",
			error_code="AUTH_INVALID_TOKEN",
		)


class AuthApiKeyMissing(AuthError):
	def __init__(self) -> None:
		super().__init__(
			message="AI service key missing",
			error_code="AUTH_AI_SERVICE_KEY_MISSING",
		)


class AuthApiKeyInvalid(AuthError):
	def __init__(self) -> None:
		super().__init__(
			message="AI service key invalid",
			error_code="AUTH_AI_SERVICE_KEY_INVALID",
		)