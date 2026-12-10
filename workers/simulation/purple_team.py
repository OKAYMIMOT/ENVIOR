"""Purple-Team Attack & Detection Replay Engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class AttackScenario:
    id: str
    method: str
    path: str
    payload: str = ""
    expected_blocked_status: tuple[int, ...] = (400, 401, 403, 429)


DEFAULT_SCENARIOS: tuple[AttackScenario, ...] = (
    AttackScenario("sqli-probe", "GET", "/search?q=' OR 1=1--"),
    AttackScenario(
        "ssrf-probe", "POST", "/fetch", payload='{"url":"http://169.254.169.254/latest"}'
    ),
    AttackScenario("auth-bypass", "GET", "/api/v1/admin"),
)


def run_purple_team_replay(
    target_url: str,
    probe_fn: Any,
    scenarios: tuple[AttackScenario, ...] = DEFAULT_SCENARIOS,
) -> dict[str, Any]:
    """Execute attack scenarios against `target_url` and correlate blocked/detected outcomes."""
    timeline: list[dict[str, Any]] = []
    blocked_count = 0
    for sc in scenarios:
        url = f"{target_url.rstrip('/')}{sc.path}"
        status = int(probe_fn(sc.method, url, sc.payload))
        blocked = status in sc.expected_blocked_status
        if blocked:
            blocked_count += 1
        timeline.append(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "scenario": sc.id,
                "url": url,
                "status": status,
                "outcome": "BLOCKED" if blocked else "EXPOSED",
            }
        )
    return {
        "target_url": target_url,
        "total_scenarios": len(scenarios),
        "blocked_count": blocked_count,
        "all_blocked": blocked_count == len(scenarios),
        "timeline": timeline,
    }
