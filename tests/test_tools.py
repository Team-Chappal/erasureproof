import json
import sys

import anyio
import pytest

from erasureproof.config import get_config
from erasureproof.policy.approval import Approver
from erasureproof.proof.audit import AuditLog, verify_chain
from erasureproof.proof.ledger import Ledger
from erasureproof.sie.client import Sie
from erasureproof.tools.handlers import build_registry
from erasureproof.workspace import Workspace


@pytest.fixture
def reg(tmp_path, monkeypatch):
    monkeypatch.delenv("EP_KILL", raising=False)
    cfg = get_config()
    cfg = cfg.model_copy(update={"policy": cfg.policy.model_copy(update={"kill_file": str(tmp_path / "KILL")})})
    ws = Workspace(cfg=cfg, sie=Sie(cfg, offline=True), arm="baseline", run_dir=tmp_path,
                   audit=AuditLog(tmp_path / "audit.jsonl"), ledger=Ledger(None), approver=Approver("deny"))
    return build_registry(ws), ws, tmp_path


def test_denied_calls_are_audited_with_rule(reg):
    r, ws, _ = reg
    out = r.call("run_sql", {"sql": "DELETE FROM auth_user"}, actor="test")
    assert out["denied"] and out["rule"] == "sql"
    assert ws.audit.entries[-1]["decision"] == "denied" and ws.audit.entries[-1]["rule"] == "sql"
    assert verify_chain(ws.audit.path)[0]


def test_unknown_tool_and_bad_args_are_denied(reg):
    r, ws, _ = reg
    assert not r.call("shell", {"cmd": "rm -rf /"}, actor="test")["ok"]
    assert ws.audit.entries[-1]["rule"] == "unknown_tool"
    assert not r.call("read_file", {"path": 3, "start_line": -1}, actor="test")["ok"]
    assert ws.audit.entries[-1]["rule"] == "schema"


def test_kill_switch_blocks_every_write(reg):
    r, ws, tmp = reg
    (tmp / "KILL").write_text("stop")
    out = r.call("run_sql", {"sql": "UPDATE t SET a = ? WHERE id = ?", "params": ["x", 1]}, actor="test")
    assert not out["ok"] and "kill switch" in out["error"]
    assert ws.audit.entries[-1]["rule"] == "kill_switch"


def test_writes_need_approval(reg):
    r, ws, _ = reg
    out = r.call("run_sql", {"sql": "UPDATE t SET a = ? WHERE id = ?", "params": ["x", 1]}, actor="test")
    assert out.get("denied") and out["rule"] == "approval"


def test_mcp_external_client():
    """A separate process speaks MCP to the same registry; a destructive call is refused over the wire."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def go():
        params = StdioServerParameters(command=sys.executable, args=["-m", "erasureproof.tools.mcp_server"])
        async with stdio_client(params) as (rd, wr), ClientSession(rd, wr) as s:
            await s.initialize()
            names = {t.name for t in (await s.list_tools()).tools}
            res = await s.call_tool("run_sql", {"sql": "DROP TABLE order_order"})
            return names, json.loads(res.content[0].text)

    names, res = anyio.run(go)
    assert {"scan_store", "search_code", "apply_patch", "remediate", "run_sql"} <= names
    assert res["denied"] and res["rule"] == "sql"
