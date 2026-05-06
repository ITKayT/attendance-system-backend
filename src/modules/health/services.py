from datetime import datetime, timezone

from shared.config.settings import get_settings


class HealthService:
	@staticmethod
	def get_status() -> dict:
		settings = get_settings()
		return {
			"status": "ok",
			"service": settings.app_name,
			"version": settings.app_version,
			"timestamp": datetime.now(tz=timezone.utc).isoformat(),
		}
