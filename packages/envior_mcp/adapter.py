"""Phase 9: Narrow, allowlisted MCP tool adapter delegating strictly to Envior API."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from packages.envior_cli.cli import api_request

ALLOWED_TOOLS = {
    "health",
    "repository.list",
    "repository.analyze",
    "software_dna.get",
    "capability.search",
    "compatibility.evaluate",
    "memory.search",
    "composition.plan",
}


def _default_requester(method: str, path: str, body: dict[str, Any] | None = None) -> Any:
    return api_request(method, path, body)


class EnviorMcpAdapter:
    """Thin MCP tool dispatcher; never duplicates business logic or exposes host shell."""

    def __init__(
        self,
        requester: Callable[[str, str, dict[str, Any] | None], Any] | None = None,
    ) -> None:
        self._req: Callable[[str, str, dict[str, Any] | None], Any] = (
            requester or _default_requester
        )

    def call_tool(self, tool_name: str, arguments: dict[str, Any] | None = None) -> Any:
        if tool_name not in ALLOWED_TOOLS:
            raise PermissionError(f"Tool '{tool_name}' is not in the Envior MCP allowlist.")
        args = arguments or {}

        if tool_name == "health":
            return self._req("GET", "/health", None)
        if tool_name == "repository.list":
            return self._req("GET", "/api/v1/repositories", None)
        if tool_name == "repository.analyze":
            return self._req("POST", f"/api/v1/repositories/{args['repo_id']}/analyze", None)
        if tool_name == "software_dna.get":
            return self._req("GET", f"/api/v1/software-dna/{args['repo_id']}", None)
        if tool_name == "capability.search":
            q = str(args.get("q", ""))
            return self._req("GET", f"/api/v1/capabilities?q={q}", None)
        if tool_name == "compatibility.evaluate":
            return self._req("POST", "/api/v1/capabilities/compatibility/evaluate", args)
        if tool_name == "memory.search":
            q = str(args.get("q", ""))
            return self._req("GET", f"/api/v1/engineering-memory?q={q}", None)
        if tool_name == "composition.plan":
            return self._req("POST", "/api/v1/compositions/plan", args)
        raise PermissionError(f"Unhandled tool: {tool_name}")
