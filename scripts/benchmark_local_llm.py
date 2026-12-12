"""Step 3: Live local Ollama hardware benchmark runner for Ryzen AI 7 / 32 GB RAM."""

from __future__ import annotations

import json
import platform
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from workers.intelligence.model_routing import benchmark_local_model  # noqa: E402


def run_ollama_benchmark(
    *,
    base_url: str = "http://localhost:11434",
    hardware: str = "Ryzen AI 7 445 / Radeon 840M / 32 GB RAM",
) -> dict[str, Any]:
    """Probe local Ollama and benchmark the first installed model, without fabricating data."""
    try:
        with urllib.request.urlopen(f"{base_url}/api/tags", timeout=3) as resp:
            tags = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
        return {
            "timestamp": datetime.now(UTC).isoformat(),
            "hardware": hardware,
            "platform": platform.platform(),
            "ollama_reachable": False,
            "reason": str(exc),
            "benchmarks": [],
        }

    models = [m.get("name", "") for m in tags.get("models", []) if m.get("name")]
    if not models:
        return {
            "timestamp": datetime.now(UTC).isoformat(),
            "hardware": hardware,
            "platform": platform.platform(),
            "ollama_reachable": True,
            "reason": "no_local_models_installed",
            "benchmarks": [],
        }

    model = models[0]

    def _invoke(prompt: str) -> str:
        payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            body = json.loads(r.read().decode("utf-8"))
            return str(body.get("response", ""))

    res = benchmark_local_model(model, _invoke, hardware=hardware, samples=2)
    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "hardware": hardware,
        "platform": platform.platform(),
        "ollama_reachable": True,
        "benchmarks": [
            {
                "model_name": res.model_name,
                "avg_latency_ms": res.avg_latency_ms,
                "passed": res.passed,
                "samples": res.samples,
                "recommended": res.recommended,
            }
        ],
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    report = run_ollama_benchmark()
    out = root / "docs" / "reports" / "LOCAL_LLM_BENCHMARK.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
