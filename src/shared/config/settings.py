from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import List, Optional

from .constants import APP_NAME, APP_VERSION, DEFAULT_LOG_LEVEL
from .environment import load_environment


def _parse_csv(value: Optional[str]) -> List[str]:
	if not value:
		return []
	return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class AppSettings:
	app_name: str
	app_version: str
	log_level: str
	allowed_origins: List[str]
	ai_service_api_key: Optional[str]


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
	load_environment()

	return AppSettings(
		app_name=os.getenv("APP_NAME", APP_NAME),
		app_version=os.getenv("APP_VERSION", APP_VERSION),
		log_level=os.getenv("LOG_LEVEL", DEFAULT_LOG_LEVEL),
		allowed_origins=_parse_csv(os.getenv("CORS_ALLOW_ORIGINS")),
		ai_service_api_key=os.getenv("AI_SERVICE_API_KEY"),
	)
