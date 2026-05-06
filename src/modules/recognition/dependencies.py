from fastapi import Header

from shared.config.settings import get_settings
from shared.exceptions import AuthApiKeyInvalid, AuthApiKeyMissing, ConfigurationError


def require_ai_service_key(x_ai_service_key: str | None = Header(None)) -> None:
	settings = get_settings()
	if not settings.ai_service_api_key:
		raise ConfigurationError(
			message="AI service key is not configured",
			error_code="AI_SERVICE_KEY_NOT_CONFIGURED",
		)

	if not x_ai_service_key:
		raise AuthApiKeyMissing()

	if x_ai_service_key != settings.ai_service_api_key:
		raise AuthApiKeyInvalid()
