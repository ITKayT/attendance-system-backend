import json
import logging
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
	def format(self, record: logging.LogRecord) -> str:
		payload = {
			"timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
			"level": record.levelname,
			"logger": record.name,
			"message": record.getMessage(),
			"module": record.module,
			"function": record.funcName,
			"line": record.lineno,
		}

		# Optional structured fields
		for key in (
			"request_id",
			"method",
			"path",
			"status_code",
			"duration_ms",
			"client",
		):
			value = getattr(record, key, None)
			if value is not None:
				payload[key] = value

		return json.dumps(payload, ensure_ascii=True)
