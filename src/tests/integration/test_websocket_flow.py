"""Manual WebSocket listener for recognition updates.

Run:
  python -m tests.integration.test_websocket_flow --url ws://localhost:8000/ws/recognition
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime

import websockets


async def listen(url: str, max_messages: int | None, timeout: float | None) -> None:
	message_count = 0
	async with websockets.connect(url) as websocket:
		print(f"connected: {url}")
		while True:
			try:
				if timeout is None:
					message = await websocket.recv()
				else:
					message = await asyncio.wait_for(websocket.recv(), timeout=timeout)
				timestamp = datetime.utcnow().isoformat(timespec="seconds") + "Z"
				print(f"{timestamp} {message}")
				message_count += 1
				if max_messages is not None and message_count >= max_messages:
					break
			except asyncio.TimeoutError:
				print("timeout waiting for message")
				break


def parse_args() -> argparse.Namespace:
	parser = argparse.ArgumentParser(description="Listen for recognition WS events")
	parser.add_argument(
		"--url",
		default="ws://localhost:8000/ws/recognition",
		help="WebSocket URL",
	)
	parser.add_argument(
		"--max-messages",
		type=int,
		default=None,
		help="Stop after N messages (default: infinite)",
	)
	parser.add_argument(
		"--timeout",
		type=float,
		default=None,
		help="Seconds to wait for a message before exiting",
	)
	return parser.parse_args()


def main() -> None:
	args = parse_args()
	try:
		asyncio.run(listen(args.url, args.max_messages, args.timeout))
	except KeyboardInterrupt:
		print("stopped")


if __name__ == "__main__":
	main()
