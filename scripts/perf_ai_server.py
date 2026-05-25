#!/usr/bin/env python3
"""Simple performance test script for the AI server.

Examples (PowerShell):
  python .\scripts\perf_ai_server.py detect --image .\tests\assets\face.jpg -n 100 -c 10
  python .\scripts\perf_ai_server.py recognise --image .\tests\assets\face.jpg -n 50 -c 5
  python .\scripts\perf_ai_server.py embed --image .\tests\assets\face.jpg -n 100 -c 10
  python .\scripts\perf_ai_server.py health -n 200 -c 20
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

DEFAULT_HOST = "172.16.75.66"
DEFAULT_DETECT_PORT = 8000
DEFAULT_EMBED_PORT = 8001
DEFAULT_PREFIX = "/api/v1"
DEFAULT_TIMEOUT = 10


@dataclass
class Result:
    ok: bool
    status: Optional[int]
    elapsed_ms: float
    error: Optional[str] = None


def build_multipart(fields: Dict[str, str], files: Dict[str, Tuple[str, bytes, str]]) -> Tuple[bytes, str]:
    boundary = "----perfBoundary%f" % time.time()
    lines: List[bytes] = []

    for name, value in fields.items():
        lines.append(b"--" + boundary.encode("ascii"))
        lines.append(
            (
                'Content-Disposition: form-data; name="%s"\r\n\r\n%s'
                % (name, value)
            ).encode("utf-8")
        )

    for name, (filename, content, content_type) in files.items():
        lines.append(b"--" + boundary.encode("ascii"))
        lines.append(
            (
                'Content-Disposition: form-data; name="%s"; filename="%s"\r\n'
                % (name, filename)
            ).encode("utf-8")
        )
        lines.append(("Content-Type: %s\r\n\r\n" % content_type).encode("utf-8"))
        lines.append(content)

    lines.append(b"--" + boundary.encode("ascii") + b"--\r\n")
    body = b"\r\n".join(lines)
    content_type = "multipart/form-data; boundary=%s" % boundary
    return body, content_type


def http_request(method: str, url: str, headers: Dict[str, str], body: Optional[bytes], timeout: int) -> Result:
    start = time.perf_counter()
    req = urllib.request.Request(url, method=method, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            _ = resp.read()
            elapsed_ms = (time.perf_counter() - start) * 1000
            return Result(True, resp.status, elapsed_ms)
    except urllib.error.HTTPError as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000
        return Result(False, exc.code, elapsed_ms, error=str(exc))
    except Exception as exc:  # noqa: BLE001
        elapsed_ms = (time.perf_counter() - start) * 1000
        return Result(False, None, elapsed_ms, error=str(exc))


def run_workers(
    make_request,
    total: int,
    concurrency: int,
) -> List[Result]:
    results: List[Result] = []
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(make_request) for _ in range(total)]
        for future in as_completed(futures):
            results.append(future.result())
    return results


def summarize(results: Iterable[Result], started_at: float) -> None:
    results_list = list(results)
    total = len(results_list)
    if total == 0:
        print("No results")
        return

    ok_count = sum(1 for r in results_list if r.ok)
    fail_count = total - ok_count
    elapsed_s = max(time.time() - started_at, 0.001)

    latencies = [r.elapsed_ms for r in results_list]
    latencies_sorted = sorted(latencies)

    def pct(p: float) -> float:
        if not latencies_sorted:
            return 0.0
        k = int(round((p / 100.0) * (len(latencies_sorted) - 1)))
        return latencies_sorted[k]

    status_counts: Dict[str, int] = {}
    for r in results_list:
        key = str(r.status) if r.status is not None else "error"
        status_counts[key] = status_counts.get(key, 0) + 1

    print("=== Summary ===")
    print("Total: %d | Success: %d | Fail: %d" % (total, ok_count, fail_count))
    print("RPS: %.2f" % (total / elapsed_s))
    print("Latency (ms): avg=%.2f min=%.2f max=%.2f" % (
        statistics.mean(latencies),
        min(latencies),
        max(latencies),
    ))
    print("p50=%.2f p90=%.2f p95=%.2f p99=%.2f" % (
        pct(50),
        pct(90),
        pct(95),
        pct(99),
    ))
    print("Status counts: %s" % json.dumps(status_counts, ensure_ascii=True))


def add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-n", "--requests", type=int, default=50, help="Total requests")
    parser.add_argument("-c", "--concurrency", type=int, default=5, help="Concurrent workers")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Target host")
    parser.add_argument("--prefix", default=DEFAULT_PREFIX, help="API prefix")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="Timeout seconds")


def build_base_url(host: str, port: int) -> str:
    return "http://%s:%d" % (host, port)


def ensure_file(path: str) -> bytes:
    if not path or not os.path.isfile(path):
        raise FileNotFoundError("Image file not found: %s" % path)
    with open(path, "rb") as f:
        return f.read()


def main() -> int:
    parser = argparse.ArgumentParser(description="AI server performance test")
    sub = parser.add_subparsers(dest="command", required=True)

    detect = sub.add_parser("detect", help="POST /faces/detect (multipart image)")
    add_common_args(detect)
    detect.add_argument("--image", required=True, help="Path to image file")
    detect.add_argument("--port", type=int, default=DEFAULT_DETECT_PORT, help="Detection port")

    recognise = sub.add_parser("recognise", help="POST /faces/recognise (base64)")
    add_common_args(recognise)
    recognise.add_argument("--image", required=True, help="Path to image file")
    recognise.add_argument("--port", type=int, default=DEFAULT_DETECT_PORT, help="Detection port")
    recognise.add_argument("--camera-id", default="lobby-cam-01", help="Camera ID")

    embed = sub.add_parser("embed", help="POST /embed (multipart image)")
    add_common_args(embed)
    embed.add_argument("--image", required=True, help="Path to image file")
    embed.add_argument("--port", type=int, default=DEFAULT_EMBED_PORT, help="Embedding port")

    health = sub.add_parser("health", help="GET /health")
    add_common_args(health)
    health.add_argument("--port", type=int, default=DEFAULT_DETECT_PORT, help="Detection port")

    root = sub.add_parser("root", help="GET /")
    add_common_args(root)
    root.add_argument("--port", type=int, default=DEFAULT_DETECT_PORT, help="Detection port")

    args = parser.parse_args()

    def make_request() -> Result:
        if args.command == "health":
            url = build_base_url(args.host, args.port) + args.prefix + "/health"
            return http_request("GET", url, {"accept": "application/json"}, None, args.timeout)
        if args.command == "root":
            url = build_base_url(args.host, args.port) + "/"
            return http_request("GET", url, {"accept": "application/json"}, None, args.timeout)
        if args.command == "detect":
            image_bytes = ensure_file(args.image)
            body, content_type = build_multipart(
                fields={},
                files={"image": (os.path.basename(args.image), image_bytes, "image/jpeg")},
            )
            url = build_base_url(args.host, args.port) + args.prefix + "/faces/detect"
            headers = {"accept": "application/json", "Content-Type": content_type}
            return http_request("POST", url, headers, body, args.timeout)
        if args.command == "recognise":
            image_bytes = ensure_file(args.image)
            b64 = base64.b64encode(image_bytes).decode("ascii")
            payload = {
                "image": "data:image/jpeg;base64,%s" % b64,
                "camera_id": args.camera_id,
            }
            body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
            url = build_base_url(args.host, args.port) + args.prefix + "/faces/recognise"
            headers = {"accept": "application/json", "Content-Type": "application/json"}
            return http_request("POST", url, headers, body, args.timeout)
        if args.command == "embed":
            image_bytes = ensure_file(args.image)
            body, content_type = build_multipart(
                fields={},
                files={"image": (os.path.basename(args.image), image_bytes, "image/jpeg")},
            )
            url = build_base_url(args.host, args.port) + args.prefix + "/embed"
            headers = {"accept": "application/json", "Content-Type": content_type}
            return http_request("POST", url, headers, body, args.timeout)
        return Result(False, None, 0.0, error="Unknown command")

    total = int(args.requests)
    concurrency = max(1, int(args.concurrency))

    started_at = time.time()
    results = run_workers(make_request, total, concurrency)
    summarize(results, started_at)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Interrupted")
        raise SystemExit(130)
