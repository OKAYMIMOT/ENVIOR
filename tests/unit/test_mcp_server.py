"""Tests for Envior JSON-RPC 2.0 stdio MCP server and new CLI subcommands."""

from __future__ import annotations

import json
from typing import Any

from packages.envior_mcp.adapter import EnviorMcpAdapter
from packages.envior_mcp.server import handle_jsonrpc


def test_mcp_server_initialize_list_call_and_deny() -> None:
    adapter = EnviorMcpAdapter(requester=lambda m, p, _b=None: {"method": m, "path": p})

    init = handle_jsonrpc({"jsonrpc": "2.0", "id": 1, "method": "initialize"}, adapter)
    assert init["result"]["serverInfo"]["name"] == "envior-mcp"

    listed = handle_jsonrpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, adapter)
    names = {t["name"] for t in listed["result"]["tools"]}
    assert "health" in names
    assert "composition.plan" in names

    called = handle_jsonrpc(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "health", "arguments": {}},
        },
        adapter,
    )
    payload: dict[str, Any] = json.loads(called["result"]["content"][0]["text"])
    assert payload == {"method": "GET", "path": "/health"}

    denied = handle_jsonrpc(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "host.shell", "arguments": {}},
        },
        adapter,
    )
    assert denied["error"]["code"] == -32601
