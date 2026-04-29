from __future__ import annotations

from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel
from pydantic.generics import GenericModel

T = TypeVar("T")


class BaseResponse(BaseModel):
	success: bool
	message: Optional[str] = None


class PaginatedResponse(GenericModel, Generic[T]):
	success: bool
	message: Optional[str] = None
	items: List[T]
	total: int