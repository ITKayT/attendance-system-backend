import logging
from typing import Optional

from .formatters import JsonFormatter


def configure_logging(level: str = "INFO") -> None:
	root_logger = logging.getLogger()
	root_logger.setLevel(level.upper())

	if root_logger.handlers:
		return

	handler = logging.StreamHandler()
	handler.setFormatter(JsonFormatter())
	root_logger.addHandler(handler)


def get_logger(name: Optional[str] = None) -> logging.Logger:
	return logging.getLogger(name or "attendance-system")