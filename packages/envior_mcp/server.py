"""Lightweight JSON-RPC 2.0 stdio MCP server delegating strictly to EnviorMcpAdapter."""

from __future__ import annotations

import json
import sys
from typing import Any

from packages.envior_mcp.adapter import ALLOWED_TOOLS, EnviorMcpAdapter


def handle_jsonrpc(request: dict[str, Any], adapter: EnviorMcpAdapter) -> dict[str, Any]:
    """Handle a single MCP JSON-RPC 2.0 request."""
    req_id = request.get("id")
    method = str(request.get("method", ""))
    params = request.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "envior-mcp", "version": "1.0.0"},
                "capabilities": {"tools": {}},
            },
        }

    if method == "tools/list":
        tools = [
            {"name": name, "description": f"Envior API tool: {name}"}
            for name in sorted(ALLOWED_TOOLS)
        ]
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}

    if method == "tools/call":
        name = str(params.get("name", ""))
        args = params.get("arguments")
        try:
            out = adapter.call_tool(name, args if isinstance(args, dict) else {})
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(out)}]},
            }
        except PermissionError as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": str(exc)}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": str(exc)}}

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Unknown method: {method}"},
    }


def serve_stdio() -> None:
    """Run the Envior MCP server over line-delimited JSON-RPC stdin/stdout."""
    adapter = EnviorMcpAdapter()
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        req = json.loads(raw)
        resp = handle_jsonrpc(req, adapter)
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    serve_stdio()
