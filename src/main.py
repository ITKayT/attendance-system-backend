# Entry point FastAPI
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
	script = Path(__file__).parent / "scripts" / "test_db_connection.py"
	if not script.exists():
		print(f"Error: test script not found: {script}", file=sys.stderr)
		return 2

	spec = importlib.util.spec_from_file_location("test_db_connection", str(script))
	if spec is None or spec.loader is None:
		print("Error loading test script", file=sys.stderr)
		return 3

	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module.main(argv)


if __name__ == "__main__":
	raise SystemExit(main())