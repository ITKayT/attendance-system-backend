from __future__ import annotations

from typing import Generic, Optional, TypeVar

from pydantic.generics import GenericModel

T = TypeVar("T")


class SuccessResponse(GenericModel, Generic[T]):
	success: bool
	message: Optional[str] = None
	data: Optional[T] = None


class CreatedResponse(GenericModel, Generic[T]):
	success: bool
	message: Optional[str] = None
	data: Optional[T] = None
	created_id: Optional[str] = None