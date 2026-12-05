"""The verifier is code, not a model. It never trusts the surgeon's report.

1. Each regression test must FAIL with the source patch reversed and PASS with it applied.
2. Oscar's own test modules for the touched apps must pass.
3. Canary replay: a fresh synthetic customer signs up and orders on the restarted, patched shop,
   is deleted through the same deletion code, and must leave nothing in the code-fixed stores.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field

from erasureproof.app_adapter import list_customers, trace_identity
from erasureproof.detect.identity import Identity
from erasureproof.tools.handlers import run_pytest
from erasureproof.workspace import Workspace
from erasureproof.world.people import Person
from erasureproof.world.target import Shop, run_django_script
from erasureproof.world.traffic import Customer


@dataclass
class RegressionCheck:
    test: str
    fails_without_patch: bool
    passes_with_patch: bool
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.fails_without_patch and self.passes_with_patch


@dataclass
class VerifyResult:
    regression: list[RegressionCheck] = field(default_factory=list)
    suite: dict = field(default_factory=dict)
    canary: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return (
            bool(self.regression)
            and all(r.ok for r in self.regression)
            and self.suite.get("passed", False)
            and self.canary.get("ok", False)
        )

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "regression": [r.__dict__ | {"ok": r.ok} for r in self.regression],
            "suite": {k: v for k, v in self.suite.items() if k != "output_tail"},
            "canary": self.canary,
        }


def _git(ws: Workspace, *args: str, input_: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ws.cfg.worktree, capture_output=True, text=True, input=input_)


def regression_tests(ws: Workspace) -> list[str]:
    _git(ws, "add", "-A", "-N")
    names = _git(ws, "diff", "--name-only").stdout.split()
    return sorted(
        n
        for n in names
        if n.startswith(ws.cfg.target.regression_test_dir) and n.endswith(".py") and n.rsplit("/", 1)[-1].startswith("test_")
    )


def check_regressions(ws: Workspace) -> list[RegressionCheck]:
    from erasureproof.tools.handlers import assert_writable

    tests = regression_tests(ws)  # marks new files intent-to-add first
    src_patch = _git(ws, "diff", "--", "src").stdout
    out = []
    for t in tests:
        with_patch = run_pytest(ws, [t])
        failed_without, detail = False, ""
        if src_patch:
            assert_writable(ws)
            rev = _git(ws, "apply", "-R", "-", input_=src_patch)
            if rev.returncode == 0:
                try:
                    without = run_pytest(ws, [t])
                finally:
                    back = _git(ws, "apply", "-", input_=src_patch)
                if back.returncode != 0 or _git(ws, "diff", "--", "src").stdout != src_patch:
                    out.append(RegressionCheck(t, False, False, "could not restore the patch after reversing it"))
                    continue
                # It must fail because of the leak: a test that cannot even import without the patch proves nothing.
                failed_without = not without["passed"] and not without["wrong_reason"]
                detail = f"without patch: {without['summary']}" + (
                    " (failed for the wrong reason: import/setup error)" if without["wrong_reason"] else ""
                )
            else:
                detail = "could not reverse the patch"
        out.append(
            RegressionCheck(t, failed_without, with_patch["passed"], f"with patch: {with_patch['summary']}; {detail}")
        )
    return out


def canary_replay(ws: Workspace, shop: Shop, stores_to_check: list[str], tag: str) -> dict:
    """Prove the fix on the running app, not only in unit tests."""
    canary = Person(
        key=f"canary_{tag}",
        first_name="Canary",
        last_name=f"Tester{tag.title()}",
        email=f"canary.{tag}@example.test",
        phone="0191 498 0999",
        line1="1 Probe Street",
        city="Testville",
        postcode="TE1 1ST",
        delivery_note="Canary order: leave at the door.",
    )
    c = Customer(shop.url, canary)
    c.register()
    c.buy(_product_id(ws))
    db = ws.stores()["db"].path
    cand = next(x for x in list_customers(db) if x.email == canary.email)
    ident: Identity = trace_identity(db, cand.user_id, canary.key)
    ws.audit.append(actor="verifier", event="canary_created", canary=canary.key, user_id=cand.user_id)
    from erasureproof.tools.handlers import assert_writable

    assert_writable(ws)
    r = run_django_script(ws.cfg, "erasureproof.world.erase", str(cand.user_id))
    ws.audit.append(actor="verifier", event="canary_deleted", canary=canary.key, user_id=cand.user_id, ok=r.returncode == 0)
    if r.returncode != 0:
        return {"ok": False, "error": r.stderr[-500:]}
    leftovers, unscanned = {}, []
    for name in stores_to_check:
        res, _ = ws.scan(name, ident)
        leftovers[name] = len(res.locations)
        if not res.scanned:
            unscanned.append(name)
    return {
        "ok": not unscanned and all(v == 0 for v in leftovers.values()),
        "stores_checked": stores_to_check,
        "stores_not_scanned": unscanned,
        "locations_left": leftovers,
        "canary_identity": ident,
        "canary_user_id": cand.user_id,
    }


def _product_id(ws: Workspace) -> int:
    from erasureproof.world.build import load_world

    return load_world(ws.cfg)["product_id"]
