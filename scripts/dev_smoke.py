"""Local end-to-end smoke check against a running Control Plane."""

from __future__ import annotations

import json
import sys
import urllib.request


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    with urllib.request.urlopen(f"{base}/health", timeout=5) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        if data.get("status") != "ok":
            print(f"Unexpected health response: {data}", file=sys.stderr)
            return 1
    print("Control Plane health check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
