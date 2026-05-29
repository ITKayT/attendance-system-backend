from typing import Any

import httpx

from core.config import settings


DEFAULT_TIMEOUT = 10


class AIClientError(Exception):
    """Base error for AI service integration failures."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class AIInvalidImageError(AIClientError):
    """Raised when the AI service rejects the uploaded image."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=400)


def _build_url(path: str) -> str:
    prefix = settings.AI_SERVER_PREFIX or ""
    if prefix and not prefix.startswith("/"):
        prefix = "/" + prefix
    prefix = prefix.rstrip("/")

    if not path.startswith("/"):
        path = "/" + path

    return "http://%s:%d%s%s" % (
        settings.AI_SERVER_HOST,
        settings.AI_SERVER_EMBED_PORT,
        prefix,
        path,
    )


def _extract_face_data(data: Any) -> dict | None:
    if not isinstance(data, dict):
        raise AIClientError("AI server returned an invalid response")

    status = data.get("status") or data.get("label")
    if status == "no_face":
        return None
    if status == "invalid_image":
        raise AIInvalidImageError(data.get("message") or "Invalid image")

    vector = data.get("vector") or data.get("embedding")
    if vector is None and isinstance(data.get("data"), dict):
        inner = data["data"]
        vector = inner.get("vector") or inner.get("embedding")

    if vector is None:
        raise AIClientError("AI server response does not include an embedding")

    face_quality = data.get("face_quality")
    if face_quality is None:
        face_quality = data.get("quality")
    if face_quality is None:
        face_quality = data.get("face_score")

    det_score = data.get("det_score")
    if det_score is None and isinstance(data.get("data"), dict):
        det_score = data["data"].get("det_score")
    if face_quality is None:
        face_quality = det_score

    return {
        "vector": vector,
        "face_quality": face_quality,
        "det_score": det_score,
    }


async def extract_face_data(
    image_bytes: bytes,
    filename: str = "image.jpg",
    content_type: str = "image/jpeg",
) -> dict | None:
    """Call AI service embed endpoint and return normalized face data."""
    timeout = settings.AI_SERVER_TIMEOUT or DEFAULT_TIMEOUT
    url = _build_url("/embed")
    files = {
        "image": (
            filename or "image.jpg",
            image_bytes,
            content_type or "image/jpeg",
        )
    }

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, files=files, headers={"accept": "application/json"})
    except httpx.RequestError as exc:
        raise AIClientError(f"Cannot connect to AI server: {exc}") from exc

    if response.status_code >= 500:
        raise AIClientError(f"AI server error {response.status_code}: {response.text[:300]}")
    if response.status_code >= 400:
        raise AIInvalidImageError(f"AI server rejected image {response.status_code}: {response.text[:300]}")

    try:
        data = response.json()
    except ValueError as exc:
        raise AIClientError("AI server returned non-JSON response") from exc

    return _extract_face_data(data)
