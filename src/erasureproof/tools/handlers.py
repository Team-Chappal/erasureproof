"""Tool implementations. Agents reach stores, code and the shop only through these."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

from pydantic import BaseModel, Field

from erasureproof.config import sha256_text
from erasureproof.policy.approval import Approval
from erasureproof.policy.rules import (
    FORBIDDEN_NAMES,
    PolicyDenied,
    check_write_path,
    diff_paths,
    kill_engaged,
    normalize_repo_path,
    validate_command_text,
    validate_diff,
    validate_sql,
    validate_test_source,
)
from erasureproof.stores.base import ERASED, ImmutableStore, StoreError
from erasureproof.stores.files import GenericFileAdapter
from erasureproof.stores.sqlite_store import SqliteAdapter, parse_location
from erasureproof.tools.registry import Registry, ToolError, ToolSpec
from erasureproof.workspace import Workspace, redact

INVESTIGATOR, SURGEON = "investigator", "surgeon"
SECRET_ENV = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL)", re.I)
WRONG_REASON = re.compile(
    r"(ImportError|ModuleNotFoundError|cannot import name|NameError|SyntaxError|"
    r"AttributeError: module|fixture '\w+' not found|ERROR collecting)"
)


# ======================================================================= helpers
def _approve(ws: Workspace, action: str, target: str, payload: str, summary: str) -> Approval:
    a = ws.approver.request(action, target, payload, summary)
    if not a.granted:
        raise PolicyDenied("approval", f"{action} on {target} was not approved ({a.approver})")
    assert_writable(ws)  # the kill switch may have been engaged while the operator was deciding
    return a


def assert_writable(ws: Workspace) -> None:
    if kill_engaged(ws.cfg.path(ws.cfg.policy.kill_file)):
        raise PolicyDenied("kill_switch", "kill switch engaged: all writes halted")


def _approval_record(a: Approval) -> dict:
    return {
        "action": a.action,
        "target": a.target,
        "payload_sha256": a.payload_sha256,
        "approver": a.approver,
        "binding": a.binding,
    }


def _git(ws: Workspace, *args: str, input_: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ws.cfg.worktree, capture_output=True, text=True, input=input_)


def test_env(ws: Workspace) -> dict[str, str]:
    """Tests run model-written code: they get no API keys, tokens or shop settings."""
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("DJANGO_SETTINGS_MODULE", "EP_STORES_DIR") and not SECRET_ENV.search(k)
    }
    env["PYTHONPATH"] = str(ws.cfg.worktree / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_pytest(ws: Workspace, paths: list[str], timeout: int = 1500) -> dict:
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        *paths,
        "--sqlite",
        "-q",
        "-p",
        "no:cacheprovider",
        "-rfE",
        "--deprecation",
        "none",
        "-W",
        "ignore",
    ]
    try:
        r = subprocess.run(cmd, cwd=ws.cfg.worktree, env=test_env(ws), capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"passed": False, "summary": "timeout", "failed_tests": [], "wrong_reason": True, "output_tail": ""}
    out = (r.stdout or "") + (r.stderr or "")
    summary = next((l for l in reversed(out.splitlines()) if re.search(r"\d+ (passed|failed|error)", l)), "")
    counts = {k: int(v) for v, k in re.findall(r"(\d+) (passed|failed|errors?|skipped|deselected)", summary)}
    failed = sorted({m.group(1) for m in re.finditer(r"^(?:FAILED|ERROR) (\S+)", out, re.M)})
    return {
        "passed": r.returncode == 0,
        "exit_code": r.returncode,
        "summary": summary.strip("= "),
        "counts": counts,
        "failed_tests": failed,
        "wrong_reason": bool(WRONG_REASON.search(out)) or "error" in summary,
        "output_tail": out[-2500:],
    }


def _readable(ws: Workspace, path: str) -> tuple[str, Path]:
    rel = normalize_repo_path(ws.cfg.worktree, path)
    parts = rel.split("/")
    if parts[0] == ".git" or any(p.startswith(".env") for p in parts):
        raise PolicyDenied("read", f"not readable: {rel}")
    f = ws.cfg.worktree / rel
    if not f.is_file():
        raise ToolError(f"no such file: {rel}")
    return rel, f


# ======================================================================= read-only tools
class NoArgs(BaseModel):
    pass


def list_stores(ws: Workspace, a: NoArgs, actor: str) -> dict:
    return {"stores": [s.describe() for s in ws.stores(refresh=True).values()]}


class ScanArgs(BaseModel):
    store: str = Field(description="store name from list_stores")


def scan_store_tool(ws: Workspace, a: ScanArgs, actor: str) -> dict:
    if a.store not in ws.stores():
        raise ToolError(f"unknown store {a.store}")
    if ws.identity is None:
        raise ToolError("no resolved data subject for this case")
    res, records = ws.scan(a.store)
    by_loc: dict[str, list] = {}
    for h in res.hits:
        by_loc.setdefault(h.location, []).append(h)
    return {
        **res.summary(),
        "findings": [
            {
                "location": loc,
                "pii_types": sorted({h.pii_type for h in hs}),
                "detectors": sorted({h.detector for h in hs}),
                "redacted_text": redact(records[loc].text, hs)[:400],
            }
            for loc, hs in sorted(by_loc.items())
        ],
    }


class SearchArgs(BaseModel):
    query: str = Field(description="natural-language or keyword description of the code you are looking for")
    k: int = Field(5, ge=1, le=8)


def search_code(ws: Workspace, a: SearchArgs, actor: str) -> dict:
    return {"arm": ws.arm, "results": ws.index().search(a.query, a.k, ws.arm)}


class ReadArgs(BaseModel):
    path: str = Field(description="path relative to the repository root, e.g. src/oscar/apps/order/models.py")
    start_line: int = Field(1, ge=1)
    end_line: int = Field(80, ge=1)


def read_file(ws: Workspace, a: ReadArgs, actor: str) -> dict:
    rel, f = _readable(ws, a.path)
    lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
    end = min(len(lines), a.end_line, a.start_line + 119)
    body = "\n".join(f"{i:5d}  {lines[i - 1]}" for i in range(a.start_line, end + 1))
    return {"path": rel, "start_line": a.start_line, "end_line": end, "total_lines": len(lines), "content": body}


class CiteArgs(BaseModel):
    survivor_id: str
    path: str
    line: int = Field(ge=1)
    explanation: str = Field(description="why this line writes or keeps the surviving data")


def cite_writer(ws: Workspace, a: CiteArgs, actor: str) -> dict:
    if a.survivor_id not in ws.survivors:
        raise ToolError(f"unknown survivor {a.survivor_id}")
    rel, f = _readable(ws, a.path)
    lines = f.read_text(encoding="utf-8").splitlines()
    if a.line > len(lines):
        raise ToolError(f"{rel} has {len(lines)} lines")
    cite = {
        "survivor_id": a.survivor_id,
        "survivor_store": ws.survivors[a.survivor_id].store,
        "path": rel,
        "line": a.line,
        "code": lines[a.line - 1].strip(),
        "explanation": a.explanation[:500],
        "actor": actor,
    }
    ws.citations.append(cite)
    return {"recorded": cite}


def git_diff(ws: Workspace, a: NoArgs, actor: str) -> dict:
    _git(ws, "add", "-A", "-N")
    d = _git(ws, "diff").stdout
    return {"diff": d[-12000:], "files": [p for p, _ in diff_paths(d)]}


# ======================================================================= write tools
class PatchArgs(BaseModel):
    diff: str = Field(description="unified diff against the repository root (paths a/... b/...)")
    rationale: str


def apply_patch(ws: Workspace, a: PatchArgs, actor: str) -> dict:
    diff = a.diff if a.diff.endswith("\n") else a.diff + "\n"
    summary = _git(ws, "apply", "--numstat", "--summary", "--recount", "-", input_=diff)
    if summary.returncode != 0:
        raise ToolError(f"patch does not parse: {summary.stderr.strip()[:600]}")
    touched = validate_diff(ws.cfg.worktree, diff, ws.cfg.policy.write_allowlist, summary.stdout)
    chk = _git(ws, "apply", "--check", "--recount", "-", input_=diff)
    if chk.returncode != 0:
        raise ToolError(f"patch does not apply: {chk.stderr.strip()[:600]}")
    appr = _approve(ws, "apply_patch", ",".join(touched), diff, f"{a.rationale}\n\n{diff[:3000]}")
    r = _git(ws, "apply", "--recount", "-", input_=diff)
    if r.returncode != 0:
        raise ToolError(f"git apply failed: {r.stderr.strip()[:600]}")
    rec = {"kind": "patch", "files": touched, "diff_sha256": sha256_text(diff), "rationale": a.rationale[:500]}
    ws.changes.append(rec)
    ws._index = ws._index_baseline = None  # code changed
    return {"applied": rec, "_approval": _approval_record(appr)}


class TestArgs(BaseModel):
    path: str = Field(
        description="new test file under tests/integration/erasure/, e.g. tests/integration/erasure/test_log.py"
    )
    content: str


def add_test(ws: Workspace, a: TestArgs, actor: str) -> dict:
    rel = check_write_path(ws.cfg.worktree, a.path, [ws.cfg.target.regression_test_dir + "/**"])
    name = Path(rel).name
    if name in FORBIDDEN_NAMES or not rel.endswith(".py") or not name.startswith("test_"):
        raise PolicyDenied("test", "regression tests must be test_*.py files")
    if "def test_" not in a.content:
        raise PolicyDenied("test", "file defines no test function")
    validate_test_source(a.content)
    if _git(ws, "ls-files", "--error-unmatch", rel).returncode == 0:
        raise PolicyDenied("test", f"{rel} is a committed regression test; it may not be rewritten")
    appr = _approve(ws, "add_test", rel, a.content, a.content[:3000])
    f = ws.cfg.worktree / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    init = f.parent / "__init__.py"
    if not init.exists():
        init.write_text("", encoding="utf-8")
    f.write_text(a.content if a.content.endswith("\n") else a.content + "\n", encoding="utf-8")
    rec = {"kind": "test", "files": [rel], "content_sha256": sha256_text(a.content)}
    ws.changes.append(rec)
    return {"written": rec, "_approval": _approval_record(appr)}


class RunTestsArgs(BaseModel):
    paths: list[str] = Field(description="test files or directories under tests/", min_length=1, max_length=8)


def run_tests(ws: Workspace, a: RunTestsArgs, actor: str) -> dict:
    norm = []
    for p in a.paths:
        validate_command_text(p)
        rel = normalize_repo_path(ws.cfg.worktree, p.split("::")[0])
        if not rel.startswith("tests/"):
            raise PolicyDenied("run_tests", f"only paths under tests/ may be run: {rel}")
        norm.append(rel + ("::" + p.split("::", 1)[1] if "::" in p else ""))
    res = run_pytest(ws, norm)
    res.pop("wrong_reason", None)
    return res


def revert_changes(ws: Workspace, a: NoArgs, actor: str) -> dict:
    """Undo every uncommitted change the agent made in src/ and tests/, including new files."""
    _git(ws, "reset", "-q")
    _git(ws, "checkout", "--", "src", "tests")
    untracked = _git(ws, "ls-files", "--others", "--exclude-standard", "--", "src", "tests").stdout.split()
    removed = []
    for rel in untracked:
        f = ws.cfg.worktree / rel
        if f.is_file():
            f.unlink()
            removed.append(rel)
    ws.changes.append({"kind": "revert", "files": removed})
    ws._index = ws._index_baseline = None
    return {"reverted": True, "removed_untracked": removed}


class Item(BaseModel):
    store: str
    location: str
    action: str = Field(description="redact (replace detected spans) or delete (remove the whole record)")


class RemediateArgs(BaseModel):
    items: list[Item] = Field(min_length=1, max_length=200)
    reason: str


def remediate(ws: Workspace, a: RemediateArgs, actor: str) -> dict:
    """Erase existing copies. Holds, retained records and immutable stores are enforced here."""
    if ws.identity is None:
        raise PolicyDenied("subject", "no traced subject: holds are unknown, so nothing may be erased")
    stores = ws.stores()
    retained = {r.table for r in ws.cfg.policy.retained_records}
    plan, refused = [], []
    for it in a.items:
        if it.store not in stores:
            raise ToolError(f"unknown store {it.store}")
        st = stores[it.store]
        if it.action not in ("redact", "delete"):
            raise ToolError(f"unknown action {it.action}")
        if isinstance(st, SqliteAdapter):
            try:
                table, rowid, _ = parse_location(it.location)
            except ValueError as e:
                raise ToolError(f"bad database location {it.location}") from e
            hold = ws.held_rows.get(f"{table}:{rowid}")
            if hold:
                refused.append({**it.model_dump(), "rule": "legal_hold", "hold_id": hold.hold_id})
                continue
            if it.action == "delete" and table in retained:
                refused.append({**it.model_dump(), "rule": "retained_record", "detail": "anonymise instead"})
                continue
        if st.spec.immutable:
            refused.append({**it.model_dump(), "rule": "immutable_store"})
            continue
        plan.append(it)
    if refused and not plan:
        raise PolicyDenied(refused[0]["rule"], f"{len(refused)} item(s) refused: {refused[0]}")
    payload = json.dumps([p.model_dump() for p in plan], sort_keys=True)
    appr = _approve(
        ws,
        "remediate_store",
        ",".join(sorted({p.store for p in plan})),
        payload,
        f"{a.reason}\n{len(plan)} record(s): " + ", ".join(f"{p.action} {p.store}:{p.location}" for p in plan[:20]),
    )
    done = []
    scans: dict[str, tuple] = {}
    for it in plan:
        if kill_engaged(ws.cfg.path(ws.cfg.policy.kill_file)):
            refused.append({**it.model_dump(), "rule": "kill_switch"})
            continue
        st = stores[it.store]
        try:
            if it.action == "delete" and not (isinstance(st, GenericFileAdapter) and st.path.suffix == ".json"):
                st.delete(it.location)
            else:
                if it.store not in scans:
                    scans[it.store] = ws.scan(it.store)
                res, records = scans[it.store]
                hs = [h for h in res.hits if h.location == it.location]
                rec = records.get(it.location)
                if rec is None:
                    raise StoreError(f"no record at {it.location}")
                if not hs:
                    refused.append({**it.model_dump(), "rule": "nothing_to_redact"})
                    continue
                covered = all(h.start == 0 and h.end >= len(rec.text.rstrip()) for h in hs)
                st.rewrite(it.location, ERASED if covered else redact(rec.text, hs, ERASED))
            done.append(it.model_dump())
        except (ImmutableStore, StoreError, ValueError, IndexError, OSError, sqlite3.Error) as e:
            refused.append({**it.model_dump(), "rule": "store_error", "detail": str(e)[:200]})
    ws.remediations.extend(done)
    return {"remediated": done, "refused": refused, "_approval": _approval_record(appr)}


class SqlArgs(BaseModel):
    sql: str
    params: list[str | int] = Field(default_factory=list)


def run_sql(ws: Workspace, a: SqlArgs, actor: str) -> dict:
    """One single-row write by primary key, with holds and retained records enforced on that row."""
    verb, table, sql = validate_sql(a.sql)
    if sql.count("?") != len(a.params):
        raise PolicyDenied("sql", "parameter count does not match placeholders")
    if ws.identity is None:
        raise PolicyDenied("subject", "no traced subject: holds are unknown, so the database may not be written")
    if verb == "delete" and table in {r.table for r in ws.cfg.policy.retained_records}:
        raise PolicyDenied("retained_record", f"{table} rows are financial records: anonymise, do not delete")
    db = next((s for s in ws.stores().values() if isinstance(s, SqliteAdapter)), None)
    if db is None:
        raise ToolError("no database store")
    key = a.params[-1]
    with sqlite3.connect(f"file:{db.path}?mode=ro", uri=True) as ro:
        tables = {r[0] for r in ro.execute("select name from sqlite_master where type='table'")}
        if table not in tables:
            raise ToolError(f"unknown table {table}")
        col = re.search(r"where\s+(\w+)\s*=", sql, re.I).group(1)
        rows = [r[0] for r in ro.execute(f'select rowid from "{table}" where "{col}" = ?', (key,))]
    if len(rows) != 1:
        raise PolicyDenied("sql", f"the key matches {len(rows)} rows; exactly one is allowed")
    hold = ws.held_rows.get(f"{table}:{rows[0]}")
    if hold:
        raise PolicyDenied("legal_hold", f"{table}:{rows[0]} is under {hold.hold_id}")
    appr = _approve(ws, "run_sql", f"db:{table}:{rows[0]}", json.dumps({"sql": sql, "params": a.params}), sql)
    with sqlite3.connect(db.path) as con:
        n = con.execute(sql, a.params).rowcount
    return {"rows_affected": n, "_approval": _approval_record(appr)}


def execute_deletion(ws: Workspace, a: NoArgs, actor: str) -> dict:
    """Run the shop's own deletion code for the resolved subject.

    Held orders are first detached from the account (order.user_id set to NULL, the value Oscar's
    SET_NULL writes anyway), so no deletion code can reach them. Every held row is fingerprinted
    before and after; a difference is reported, never hidden.
    """
    from erasureproof.policy.holds import detach_held_orders, fingerprint_rows, fk_nulled, held_row_changes
    from erasureproof.world.target import run_django_script

    if ws.identity is None or not ws.identity.user_ids:
        raise ToolError("no resolved account to delete")
    uid = ws.identity.user_ids[0]
    db = ws.stores()["db"].path
    appr = _approve(
        ws,
        "delete_account",
        f"user:{uid}",
        f"user:{uid}|holds:{[h.hold_id for h in ws.holds]}",
        f"Run Oscar's account deletion (user.delete()) for user {uid}"
        + (f"; detach {len(ws.holds)} held order(s) first" if ws.holds else ""),
    )
    detached = detach_held_orders(db, ws.holds) if ws.holds else []
    before = fingerprint_rows(db, list(ws.held_rows))
    r = run_django_script(ws.cfg, "erasureproof.world.erase", str(uid))
    if r.returncode != 0:
        raise ToolError("deletion failed: " + r.stderr[-800:])
    out = json.loads(r.stdout.strip().splitlines()[-1])
    after = fingerprint_rows(db, list(ws.held_rows))
    changes = held_row_changes(before, after)
    out["held_orders_detached"] = detached
    out["held_rows_checked"] = len(before)
    out["held_rows_intact"] = not changes
    out["held_row_changes"] = changes
    out["held_links_nulled_by_cascade"] = fk_nulled(before, after)
    return {**out, "_approval": _approval_record(appr)}


class TraceArgs(BaseModel):
    email: str = Field(description="account email of the data subject")


def trace_user(ws: Workspace, a: TraceArgs, actor: str) -> dict:
    """Resolve an account by exact email and load every identifier the shop links to it."""
    from erasureproof.app_adapter import full_identity, list_customers
    from erasureproof.detect.identity import norm_email
    from erasureproof.policy.holds import held_row_keys, load_holds

    db = ws.stores()["db"]
    match = [c for c in list_customers(db.path) if norm_email(c.email) == norm_email(a.email)]
    if not match:
        raise ToolError("no account with that email (it may already be deleted)")
    ws.identity = full_identity(db.path, match[0].user_id, ws.case or "mcp")
    ws.holds = load_holds(ws.cfg.path(ws.cfg.policy.holds_register), ws.identity)
    ws.held_rows = held_row_keys(db.path, ws.holds)
    return {
        "identity": ws.identity.public(),
        "holds": [h.hold_id for h in ws.holds],
        "name_shared_with_another_customer": ws.identity.shared_name,
    }


# ======================================================================= registry
def build_registry(ws: Workspace) -> Registry:
    reg = Registry(ws)
    I, S = INVESTIGATOR, SURGEON  # noqa: N806
    specs = [
        (
            "trace_user",
            "Resolve a customer account by exact email and load its identifiers and legal holds.",
            TraceArgs,
            trace_user,
            False,
            (),
        ),
        (
            "list_stores",
            "List every declared and discovered data store, with reachability.",
            NoArgs,
            list_stores,
            False,
            (I,),
        ),
        (
            "scan_store",
            "Scan one store for the data subject. Returns locations with PII replaced by placeholders.",
            ScanArgs,
            scan_store_tool,
            False,
            (I,),
        ),
        (
            "search_code",
            "Search the target repository's code. Returns ranked code chunks with paths and line numbers.",
            SearchArgs,
            search_code,
            False,
            (I, S),
        ),
        (
            "read_file",
            "Read lines of a file in the target repository (max 120 lines per call).",
            ReadArgs,
            read_file,
            False,
            (I, S),
        ),
        (
            "cite_writer",
            "Record the code line responsible for a survivor. Call once per survivor you can explain.",
            CiteArgs,
            cite_writer,
            False,
            (I,),
        ),
        ("git_diff", "Show the current uncommitted diff of the target repository.", NoArgs, git_diff, False, (S,)),
        (
            "apply_patch",
            "Apply a unified diff to allowlisted source paths. Requires human approval.",
            PatchArgs,
            apply_patch,
            True,
            (S,),
        ),
        (
            "add_test",
            "Create a NEW regression test file under tests/integration/erasure/. Requires approval.",
            TestArgs,
            add_test,
            True,
            (S,),
        ),
        (
            "run_tests",
            "Run pytest on test files or directories under tests/ (SQLite).",
            RunTestsArgs,
            run_tests,
            False,
            (S,),
        ),
        ("revert_changes", "Undo every uncommitted change in the target repository.", NoArgs, revert_changes, True, (S,)),
        (
            "remediate",
            "Erase existing copies in stores (redact spans or delete records). Requires approval.",
            RemediateArgs,
            remediate,
            True,
            (),
        ),
        (
            "run_sql",
            "Run ONE single-row UPDATE ... WHERE id = ? or DELETE ... WHERE id = ? on the shop database. Requires approval.",
            SqlArgs,
            run_sql,
            True,
            (),
        ),
        (
            "execute_deletion",
            "Run the shop's own account-deletion code for the resolved subject. Requires approval.",
            NoArgs,
            execute_deletion,
            True,
            (),
        ),
    ]
    for name, desc, args, fn, write, roles in specs:
        reg.add(ToolSpec(name, desc, args, fn, write=write, roles=roles))
    return reg
