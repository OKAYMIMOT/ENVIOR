"""Phase 9: Narrow, allowlisted MCP tool adapter delegating strictly to Envior API."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from urllib.parse import quote

from packages.common_models.rbac import Permission, Role, has_permission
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
    "jobs.list",
    "jobs.status",
    "jobs.create",
    "jobs.cancel",
}

TOOL_PERMISSIONS: dict[str, Permission | None] = {
    "health": None,
    "repository.list": Permission.PROJECT_READ,
    "repository.analyze": Permission.ENV_CREATE,
    "software_dna.get": Permission.PROJECT_READ,
    "capability.search": Permission.PROJECT_READ,
    "compatibility.evaluate": Permission.PROJECT_READ,
    "memory.search": Permission.PROJECT_READ,
    "composition.plan": Permission.ENV_CREATE,
    "jobs.list": Permission.PROJECT_READ,
    "jobs.status": Permission.PROJECT_READ,
    "jobs.create": Permission.ENV_CREATE,
    "jobs.cancel": Permission.ENV_CREATE,
}


def _safe_path_segment(value: Any, *, field: str) -> str:
    text = str(value).strip()
    if not text or "/" in text or "\\" in text or ".." in text or "?" in text or "#" in text:
        raise ValueError(f"Invalid path segment for '{field}': {value!r}")
    return text


def _default_requester(method: str, path: str, body: dict[str, Any] | None = None) -> Any:
    return api_request(method, path, body)


class EnviorMcpAdapter:
    """Thin MCP tool dispatcher; never duplicates business logic or exposes host shell."""

    def __init__(
        self,
        requester: Callable[[str, str, dict[str, Any] | None], Any] | None = None,
        *,
        caller_role: Role | None = None,
        is_project_member: bool = True,
    ) -> None:
        self._req: Callable[[str, str, dict[str, Any] | None], Any] = (
            requester or _default_requester
        )
        self._caller_role = caller_role
        self._is_project_member = is_project_member

    def call_tool(self, tool_name: str, arguments: dict[str, Any] | None = None) -> Any:
        if tool_name not in ALLOWED_TOOLS:
            raise PermissionError(f"Tool '{tool_name}' is not in the Envior MCP allowlist.")
        required_perm = TOOL_PERMISSIONS.get(tool_name)
        if (
            required_perm is not None
            and self._caller_role is not None
            and not has_permission(
                self._caller_role, required_perm, is_project_member=self._is_project_member
            )
        ):
            raise PermissionError(
                f"Role '{self._caller_role.value}' lacks permission "
                f"'{required_perm.value}' for tool '{tool_name}'."
            )
        args = arguments or {}

        if tool_name == "health":
            return self._req("GET", "/health", None)
        if tool_name == "repository.list":
            return self._req("GET", "/api/v1/repositories", None)
        if tool_name == "repository.analyze":
            repo_id = _safe_path_segment(args["repo_id"], field="repo_id")
            return self._req("POST", f"/api/v1/repositories/{repo_id}/analyze", None)
        if tool_name == "software_dna.get":
            repo_id = _safe_path_segment(args["repo_id"], field="repo_id")
            return self._req("GET", f"/api/v1/software-dna/{repo_id}", None)
        if tool_name == "capability.search":
            q = quote(str(args.get("q", "")), safe="")
            return self._req("GET", f"/api/v1/capabilities?q={q}", None)
        if tool_name == "compatibility.evaluate":
            return self._req("POST", "/api/v1/capabilities/compatibility/evaluate", args)
        if tool_name == "memory.search":
            q = quote(str(args.get("q", "")), safe="")
            return self._req("GET", f"/api/v1/engineering-memory?q={q}", None)
        if tool_name == "composition.plan":
            return self._req("POST", "/api/v1/compositions/plan", args)
        if tool_name == "jobs.list":
            return self._req("GET", "/api/v1/jobs", None)
        if tool_name == "jobs.status":
            job_id = _safe_path_segment(args["job_id"], field="job_id")
            return self._req("GET", f"/api/v1/jobs/{job_id}", None)
        if tool_name == "jobs.create":
            return self._req("POST", "/api/v1/jobs", args)
        if tool_name == "jobs.cancel":
            job_id = _safe_path_segment(args["job_id"], field="job_id")
            return self._req("POST", f"/api/v1/jobs/{job_id}/cancel", None)
        raise PermissionError(f"Unhandled tool: {tool_name}")
