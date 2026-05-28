import json
import time
import urllib.error
import urllib.request
from typing import Any

from core.config import settings


DEFAULT_TIMEOUT = 10


def _build_multipart(image_bytes: bytes, filename: str) -> tuple[bytes, str]:
    boundary = "----aiBoundary%f" % time.time()
    lines: list[bytes] = []

    lines.append(b"--" + boundary.encode("ascii"))
    lines.append(
        ("Content-Disposition: form-data; name=\"image\"; filename=\"%s\"" % filename).encode(
            "utf-8"
        )
    )
    lines.append(b"Content-Type: image/jpeg")
    lines.append(b"")
    lines.append(image_bytes)
    lines.append(b"--" + boundary.encode("ascii") + b"--\r\n")

    body = b"\r\n".join(lines)
    return body, "multipart/form-data; boundary=%s" % boundary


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
        return None

    if data.get("label") == "no_face":
        return None

    vector = data.get("vector") or data.get("embedding")
    if vector is None and isinstance(data.get("data"), dict):
        inner = data.get("data")
        vector = inner.get("vector") or inner.get("embedding")

    if vector is None:
        return None

    face_quality = data.get("face_quality")
    if face_quality is None:
        face_quality = data.get("quality")
    if face_quality is None:
        face_quality = data.get("face_score")

    det_score = data.get("det_score")
    if det_score is None and isinstance(data.get("data"), dict):
        det_score = data.get("data", {}).get("det_score")
    if face_quality is None:
        face_quality = det_score

    return {
        "vector": vector,
        "face_quality": face_quality,
        "det_score": det_score,
    }


def extract_face_data(image_bytes: bytes, filename: str = "image.jpg") -> dict | None:
    """Call AI server embed endpoint to get vector and quality score."""
    timeout = settings.AI_SERVER_TIMEOUT or DEFAULT_TIMEOUT
    body, content_type = _build_multipart(image_bytes=image_bytes, filename=filename)
    url = _build_url("/embed")
    headers = {
        "accept": "application/json",
        "Content-Type": content_type,
    }

    req = urllib.request.Request(url, method="POST", data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = resp.read().decode("utf-8")
            data = json.loads(payload) if payload else {}
            return _extract_face_data(data)
    except urllib.error.HTTPError as exc:
        print("AI server HTTP error:", exc)
        return None
    except Exception as exc:  # noqa: BLE001
        print("AI server error:", exc)
        return None
