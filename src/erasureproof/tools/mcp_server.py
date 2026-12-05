"""Serve the same tool registry over MCP (stdio), so any coding agent can use it.

External clients get exactly the internal policy: allowlist, destructive-action rules, kill
switch, approval (mode from EP_APPROVAL_MODE, default `deny` because stdio has no terminal),
and the hash-chained audit log.
"""

from __future__ import annotations

import json
import os
import time

import anyio
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from erasureproof.config import get_config
from erasureproof.policy.approval import Approver
from erasureproof.proof.audit import AuditLog
from erasureproof.proof.ledger import Ledger, use_ledger
from erasureproof.sie.client import Sie
from erasureproof.tools.handlers import build_registry
from erasureproof.workspace import Workspace


def make_workspace(run_dir=None) -> Workspace:
    cfg = get_config()
    run_dir = run_dir or cfg.path(f"runs/mcp-{time.strftime('%Y%m%d-%H%M%S')}")
    ledger = Ledger(run_dir / "ledger.jsonl")
    use_ledger(ledger)
    return Workspace(
        cfg=cfg,
        sie=Sie(cfg),
        arm=os.environ.get("EP_ARM", "sie"),
        run_dir=run_dir,
        audit=AuditLog(run_dir / "audit.jsonl"),
        ledger=ledger,
        approver=Approver(os.environ.get("EP_APPROVAL_MODE", "deny")),
        case="mcp",
    )


def build_server(ws: Workspace) -> Server:
    reg = build_registry(ws)

    async def on_list_tools(ctx, params) -> types.ListToolsResult:
        return types.ListToolsResult(
            tools=[
                types.Tool(name=t.name, description=t.description, inputSchema=t.args.model_json_schema())
                for t in reg.tools.values()
            ]
        )

    async def on_call_tool(ctx, params: types.CallToolRequestParams) -> types.CallToolResult:
        args = dict(params.arguments or {})
        result = await anyio.to_thread.run_sync(lambda: reg.call(params.name, args, actor="mcp-client"))
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=json.dumps(result, default=str))],
            isError=not result.get("ok", False),
        )

    return Server("erasureproof", version="0.1.0", on_list_tools=on_list_tools, on_call_tool=on_call_tool)


async def _serve() -> None:
    ws = make_workspace()
    server = build_server(ws)
    async with stdio_server() as (r, w):
        await server.run(r, w, server.create_initialization_options())


def serve() -> None:
    anyio.run(_serve)


if __name__ == "__main__":
    serve()
