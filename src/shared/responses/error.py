from __future__ import annotations

from typing import Any, Dict, Optional

from pydantic import BaseModel

from .base import BaseResponse


class ErrorResponse(BaseResponse):
	error_code: str
	details: Optional[Dict[str, Any]] = None