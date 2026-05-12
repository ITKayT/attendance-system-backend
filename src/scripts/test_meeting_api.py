from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen


BASE_URL = os.getenv("API_BASE_URL", "http://localhost:7000")


def request_json(
	method: str,
	path: str,
	payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
	data = None
	headers = {"Accept": "application/json"}

	if payload is not None:
		data = json.dumps(payload).encode("utf-8")
		headers["Content-Type"] = "application/json"

	request = Request(
		f"{BASE_URL}{path}",
		data=data,
		headers=headers,
		method=method,
	)

	try:
		with urlopen(request, timeout=10) as response:
			return json.loads(response.read().decode("utf-8"))
	except HTTPError as exc:
		error_body = exc.read().decode("utf-8")
		raise RuntimeError(
			f"{method} {path} failed with {exc.code}: {error_body}"
		) from exc


def print_response(label: str, response: dict[str, Any]) -> None:
	print(f"\n{label}")
	print(json.dumps(response, indent=2, default=str))


def main() -> int:
	start_at = datetime.now().replace(microsecond=0) + timedelta(hours=1)
	end_at = start_at + timedelta(minutes=45)
	payload = {
		"event_code": f"MTG-API-{datetime.now().strftime('%Y%m%d%H%M%S')}",
		"title": "API Test Meeting",
		"start_at": start_at.isoformat(),
		"end_at": end_at.isoformat(),
		"room_id": "11111111-1111-1111-1111-111111111111",
	}

	print_response("List rooms", request_json("GET", "/meeting-rooms"))
	print_response("List meetings", request_json("GET", "/meeting-rooms/meetings"))

	created = request_json("POST", "/meeting-rooms/meetings", payload)
	print_response("Create meeting", created)

	meeting_id = created["data"]["id"]
	print_response(
		"Get meeting",
		request_json("GET", f"/meeting-rooms/meetings/{meeting_id}"),
	)

	print_response(
		"Update meeting",
		request_json(
			"PATCH",
			f"/meeting-rooms/meetings/{meeting_id}",
			{"title": "Updated API Test Meeting"},
		),
	)

	print_response(
		"Delete meeting",
		request_json("DELETE", f"/meeting-rooms/meetings/{meeting_id}"),
	)
	return 0


if __name__ == "__main__":
	raise SystemExit(main())