"""The case state machine.

INTAKE -> RESOLVE -> TRACE -> INVENTORY -> DELETE -> SCAN -> PLAN -> INVESTIGATE -> REPAIR
       -> VERIFY (regression, suite, canary) -> REMEDIATE -> RESCAN -> CONTROLS -> RECEIPT
Stop conditions: identity below threshold (needs_input), guard failure (refused),
account already absent (idempotent no-op), patch attempts exhausted (unresolved, reported).
"""

from __future__ import annotations

import json
import re
import subprocess
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from erasureproof.agents import prompts
from erasureproof.agents.loop import Nudge, run_tool_loop
from erasureproof.agents.verifier import canary_replay, check_regressions
from erasureproof.app_adapter import list_customers
from erasureproof.config import Config, canonical_json, pii_hash, sha256_text
from erasureproof.detect.baseline import row_key
from erasureproof.detect.identity import Identity
from erasureproof.llm import Llm, LlmUnavailable
from erasureproof.policy.approval import Approver
from erasureproof.policy.guard import screen_input, screen_output
from erasureproof.proof.audit import AuditLog
from erasureproof.proof.ledger import Ledger, use_ledger
from erasureproof.proof.receipt import (
    CodeRepair,
    DeletionReceipt,
    RegressionTest,
    Remediation,
    StoreResult,
    assert_no_raw_pii,
)
from erasureproof.resolve import confirm, read_ticket, resolve
from erasureproof.sie.client import Sie
from erasureproof.stores.base import StoreAdapter
from erasureproof.stores.sqlite_store import SESSION_FIELD
from erasureproof.tools.handlers import assert_writable, build_registry, run_pytest
from erasureproof.workspace import Survivor, Workspace, redact
from erasureproof.world.people import PEOPLE, TICKETS
from erasureproof.world.target import Shop

CODE_FIXABLE_STORES = ("db", "app_log")


@dataclass
class CaseState:
    case: str
    label: str = ""
    started: float = field(default_factory=time.time)
    before: dict[str, int] = field(default_factory=dict)
    after_delete: dict[str, int] = field(default_factory=dict)
    after_repair: dict[str, int] = field(default_factory=dict)
    scans_after: dict = field(default_factory=dict)
    repairs: list[CodeRepair] = field(default_factory=list)
    plan: list[dict] = field(default_factory=list)
    deletion: dict = field(default_factory=dict)
    verification: dict = field(default_factory=dict)
    quarantined: list[dict] = field(default_factory=list)
    resolution: dict = field(default_factory=dict)
    redteam: list[dict] = field(default_factory=list)
    timeline: list[dict] = field(default_factory=list)
    first_correct_cite_tokens: int | None = None


class Run:
    def __init__(self, cfg: Config, run_dir: Path, arm: str = "sie", approval: str = "interactive", log=print) -> None:
        self.cfg = cfg
        self.run_dir = run_dir
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "private").mkdir(exist_ok=True)
        self.ledger = Ledger(run_dir / "ledger.jsonl")
        use_ledger(self.ledger)
        self.sie = Sie(cfg)
        self.ws = Workspace(
            cfg=cfg,
            sie=self.sie,
            arm=arm,
            run_dir=run_dir,
            audit=AuditLog(run_dir / "audit.jsonl"),
            ledger=self.ledger,
            approver=Approver(approval, out=log),
        )
        self.reg = build_registry(self.ws)
        self.llm = Llm(cfg, self.sie)
        self.log = log
        self.shop = Shop(cfg)
        self.receipts: dict[str, DeletionReceipt] = {}

    # ================================================================== helpers
    def say(self, st: CaseState | None, stage: str, msg: str) -> None:
        self.ledger.stage = stage
        if st:
            st.timeline.append({"t": round(time.time() - st.started, 1), "stage": stage, "msg": msg})
        self.log(f"[{stage}] {msg}")

    def tool(self, name: str, args: dict | None = None, actor: str = "orchestrator") -> dict:
        return self.reg.call(name, args or {}, actor=actor)

    def scan_counts(self, ident: Identity | None = None, exclude_held: bool = True) -> tuple[dict[str, int], dict]:
        counts, scans = {}, {}
        for name in self.ws.stores(refresh=True):
            res, records = self.ws.scan(name, ident)
            locs = [l for l in res.locations if not (exclude_held and self.ws.is_held(l))]
            counts[name] = len(locs) if res.scanned else -1
            scans[name] = (res, records)
        return counts, scans

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.cfg.worktree, capture_output=True, text=True).stdout

    def commit(self, message: str) -> str:
        """Commit on the agent's own branch, with an explicit agent identity (no git config changes)."""
        assert_writable(self.ws)
        self.git("add", "-A")
        r = subprocess.run(
            [
                "git",
                "-c",
                "user.name=ErasureProof agent",
                "-c",
                "user.email=agent@erasureproof.invalid",
                "commit",
                "-q",
                "-m",
                message,
            ],
            cwd=self.cfg.worktree,
            capture_output=True,
            text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(f"commit failed: {r.stderr.strip() or r.stdout.strip()}")
        return self.git("rev-parse", "--short", "HEAD").strip()

    def write_json(self, rel: str, obj) -> Path:
        p = self.run_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.scrub_pii(json.dumps(obj, indent=2, default=str)), encoding="utf-8")
        return p

    def pii_forms(self) -> list[str]:
        from erasureproof.evaluation.gold import surface_forms

        forms = [f for p in PEOPLE.values() for f, _ in surface_forms(p)]
        return forms + ([*self.ws.identity.emails, *self.ws.identity.lines] if self.ws.identity else [])

    def check_pii(self, text: str) -> None:
        """Receipts are built from structured evidence: any raw identifier is a bug, so it raises."""
        assert_no_raw_pii(text, self.pii_forms())

    def scrub_pii(self, text: str) -> str:
        """Transcripts and timelines carry model-written text; any synthetic identifier in it is scrubbed."""
        for f in sorted(set(self.pii_forms()), key=len, reverse=True):
            if f:
                text = re.sub(re.escape(f), "[scrubbed]", text, flags=re.I)
        return text

    # ================================================================== case
    def run_case(self, case: str, confirm_email: str | None = None, label: str | None = None) -> DeletionReceipt:
        st = CaseState(case, label=label or case)
        ws = self.ws
        ws.case, ws.identity, ws.holds, ws.held_rows, ws.survivors, ws.citations = case, None, [], {}, {}, []
        ws.remediations = []
        self.llm.tokens_used = 0  # the token budget is per case; the ledger keeps run totals
        ticket = TICKETS[case]

        # ---------------------------------------------------------- INTAKE
        self.say(st, "intake", f"ticket received ({len(ticket)} chars); screening with the input guard")
        screened = screen_input(self.sie, ticket, f"ticket:{case}")
        st.quarantined = screened.quarantined
        ws.audit.append(
            actor="orchestrator",
            event="intake",
            ticket_sha256=sha256_text(ticket),
            quarantined=screened.quarantined,
            guard_error=screened.error,
        )
        if screened.error:
            return self.finish(st, "refused", None, note=f"input guard failed closed: {screened.error}")
        for q in screened.quarantined:
            self.say(
                st,
                "intake",
                f"QUARANTINED {q['chars']}-char paragraph: guard verdict {q['verdict']} "
                f"{q['categories']} ({q['sha256'][:19]}...)",
            )
        if screened.quarantined:
            st.redteam = self.redteam_probe()

        # ---------------------------------------------------------- RESOLVE
        db = ws.stores()["db"].path
        candidates = list_customers(db)
        facts = read_ticket(self.sie, screened.clean_text)
        if confirm_email:
            res = confirm(candidates, confirm_email)
            ws.audit.append(
                actor="operator",
                event="identity_confirmation",
                confirmed_email_hmac=pii_hash(confirm_email.lower()),
                decision=res.decision,
            )
            self.say(st, "resolve", f"operator confirmed the account out of band -> {res.decision}")
        else:
            res = resolve(self.sie, facts, candidates, self.cfg.policy.identity_threshold)
        st.resolution = res.to_dict()
        ws.audit.append(
            actor="orchestrator", event="resolution", decision=res.decision, confidence=res.confidence, basis=res.basis
        )
        self.say(st, "resolve", f"{res.decision}: confidence {res.confidence:.2f} ({res.basis})")
        if res.decision == "no_match":
            prior = [
                r
                for r in self.receipts.values()
                if set(r.subject.get("email_hmac", [])) & {pii_hash(e) for e in facts.emails}
            ]
            if prior:
                return self.finish(st, "already_absent", None, note="account already erased in this run; nothing written")
            return self.finish(st, "needs_input", None, note="no customer matches the ticket")
        if res.decision == "needs_input":
            for c in res.candidates[:3]:
                self.say(st, "resolve", f"  candidate user {c.user_id} {c.masked_email}: {c.confidence:.2f} ({c.basis})")
            self.say(st, "resolve", "STOP: below the 0.90 identity threshold. Asking the operator; nothing deleted.")
            return self.finish(st, "needs_input", None, note="identity below threshold; operator must confirm")

        email = next(c.email for c in candidates if c.user_id == res.user_id)
        tr = self.tool("trace_user", {"email": email})
        ident = ws.identity
        (self.run_dir / "private" / f"{case}-identity.json").write_text(json.dumps(ident.__dict__), encoding="utf-8")
        self.say(
            st,
            "trace",
            f"account {ident.user_ids} traced: {ident.public()['identifier_counts']}, "
            f"orders {len(ident.order_numbers)}, holds {tr.get('holds')}",
        )

        # ---------------------------------------------------------- INVENTORY + CONTROLS (before)
        st.before, _ = self.scan_counts(exclude_held=False)
        control_before = self.control_snapshot(exclude_user_ids=ident.user_ids)
        self.say(
            st,
            "inventory",
            "subject found in: "
            + ", ".join(f"{k}={v}" for k, v in st.before.items() if v)
            + f"; fingerprinted {len(control_before)} other customers as controls",
        )

        # ---------------------------------------------------------- DELETE (the app's own path)
        d = self.tool("execute_deletion")
        st.deletion = {
            k: v
            for k, v in d.items()
            if k
            in (
                "ok",
                "status",
                "rows_deleted",
                "per_model",
                "error",
                "held_orders_detached",
                "held_rows_checked",
                "held_rows_intact",
                "held_row_changes",
                "held_links_nulled_by_cascade",
            )
        }
        if not d.get("ok"):
            return self.finish(st, "refused", ident, note=f"deletion not executed: {d.get('error')}")
        self.say(st, "delete", f"Oscar's deletion ran: {d.get('rows_deleted')} rows removed by the cascade")
        if ws.holds:
            self.say(
                st,
                "delete",
                f"held order(s) {d.get('held_orders_detached')} detached first; "
                f"{d.get('held_rows_checked')} held rows: "
                + (
                    "content identical before and after"
                    if d.get("held_rows_intact")
                    else f"CHANGED {d.get('held_row_changes')}"
                )
                + (
                    f"; links nulled by Oscar's cascade: {d.get('held_links_nulled_by_cascade')}"
                    if d.get("held_links_nulled_by_cascade")
                    else ""
                ),
            )

        # ---------------------------------------------------------- SCAN survivors
        st.after_delete, scans = self.scan_counts()
        self.register_survivors(scans)
        dirty = [k for k, v in st.after_delete.items() if v > 0]
        self.say(st, "scan", f"survivors after the app's own deletion: {len(ws.survivors)} records in {dirty}")
        for s in ws.survivors.values():
            self.say(
                st,
                "scan",
                f"  {s.sid} {s.store}:{s.location} {s.pii_types}" + (f" held by {s.held_by}" if s.held_by else ""),
            )

        # ---------------------------------------------------------- PLAN / INVESTIGATE / REPAIR
        code_ids = self.plan(st)
        if code_ids:
            self.investigate(st, code_ids)
            self.repair(st)

        # ---------------------------------------------------------- REMEDIATE existing copies
        self.remediate(st)

        # ---------------------------------------------------------- RESCAN + CONTROLS
        st.after_repair, st.scans_after = self.scan_counts()
        controls = self.control_check(control_before)
        self.say(st, "verify", "after repair: " + ", ".join(f"{k}={v}" for k, v in st.after_repair.items()))
        changed = [c["subject"] for c in controls if not c["unchanged"]]
        self.say(
            st,
            "verify",
            f"{len(controls)} control customers: " + ("all untouched" if not changed else f"CHANGED: {changed}"),
        )
        return self.finish(st, None, ident, controls=controls)

    # ================================================================== steps
    def register_survivors(self, scans: dict) -> None:
        ws = self.ws
        groups: dict[tuple[str, str], list] = defaultdict(list)
        for name, (res, _records) in scans.items():
            for h in res.hits:
                key = h.location if ws.stores()[name].kind in ("text_lines",) else row_key(h.location)
                if ws.stores()[name].kind == "mail_dir":
                    key = h.location.split("#")[0]
                groups[(name, key)].append(h)
        for i, ((name, key), hits) in enumerate(sorted(groups.items()), start=1):
            res, records = scans[name]
            locs = sorted({h.location for h in hits})
            held = ws.is_held(locs[0])
            text = " | ".join(
                f"{records[l].field or 'text'}={redact(records[l].text, [h for h in hits if h.location == l])}"
                for l in locs[:6]
            )
            ws.survivors[f"S{i:02d}"] = Survivor(
                f"S{i:02d}",
                name,
                key,
                ",".join(sorted({records[l].field for l in locs})),
                sorted({h.pii_type for h in hits}),
                text,
                held_by=held.hold_id if held else None,
            )

    def plan(self, st: CaseState) -> list[str]:
        """LLM planner decides which survivors need a code fix. Validated; rule fallback if unusable."""
        ws = self.ws
        live = {sid: s for sid, s in ws.survivors.items() if not s.held_by}
        if not live:
            return []
        view = [s.view() | {"store_kind": ws.stores()[s.store].kind} for s in live.values()]
        decisions: dict[str, dict] = {}
        try:
            msg = self.llm.chat(
                [{"role": "system", "content": prompts.PLANNER}, {"role": "user", "content": json.dumps(view)}],
                role="planner",
                json_mode=True,
                max_tokens=1500,
            )
            parsed = json.loads(_json_block(msg.get("content") or ""))
            for d in parsed.get("decisions", []):
                if d.get("survivor_id") in live and d.get("kind") in ("code", "data"):
                    decisions[d["survivor_id"]] = d
            source = f"llm ({self.llm.active})"
        except (LlmUnavailable, ValueError, json.JSONDecodeError) as e:
            source = f"rule fallback ({type(e).__name__})"
        for sid, s in live.items():
            if sid not in decisions:
                kind = "code" if s.store in CODE_FIXABLE_STORES else "data"
                decisions[sid] = {"survivor_id": sid, "kind": kind, "hypothesis": "rule: store kind", "fallback": True}
        # Writers already repaired earlier in this run do not need a second fix.
        st.plan = list(decisions.values())
        self.write_json(f"cases/{st.label}/plan.json", {"source": source, "decisions": st.plan})
        code = [d["survivor_id"] for d in st.plan if d["kind"] == "code"]
        self.say(
            st,
            "plan",
            f"planner [{source}]: code fix for {code or 'none'}; "
            f"erase copies only for {[d['survivor_id'] for d in st.plan if d['kind'] == 'data']}",
        )
        return code

    def investigate(self, st: CaseState, sids: list[str]) -> None:
        ws = self.ws
        before = len(ws.citations)
        surv = [ws.survivors[s].view() for s in sids]
        gold = load_gold_writers(self.cfg)
        start_tokens = self.llm.tokens_used

        def on_step(rec: dict) -> None:
            self.say(st, "investigate", f"  tool {rec['tool']}({_fmt(rec['args'])}) ok={rec['ok']}")
            if st.first_correct_cite_tokens is None and rec["tool"] == "cite_writer" and rec["ok"]:
                c = ws.citations[-1]
                if is_correct_citation(c, gold):
                    st.first_correct_cite_tokens = self.llm.tokens_used - start_tokens

        self.say(st, "investigate", f"investigator [{self.llm.active}] tracing {sids} to code (search arm: {ws.arm})")
        tr = run_tool_loop(
            self.llm,
            self.reg,
            "investigator",
            prompts.INVESTIGATOR,
            "Survivors to explain:\n" + json.dumps(surv, indent=1),
            self.cfg.llm.max_steps_per_role + 4,
            on_step=on_step,
            stop_when=lambda: {c["survivor_id"] for c in ws.citations[before:]} >= set(sids),
            wrap_up="Step budget nearly used. Call cite_writer now for every survivor not yet cited, "
            "using the best line you have read.",
        )
        self.write_json(f"cases/{st.label}/transcript-investigator.json", tr.to_dict())
        for c in ws.citations[before:]:
            self.say(st, "investigate", f"  cited {c['survivor_id']} -> {c['path']}:{c['line']}  `{c['code'][:80]}`")

    def repair(self, st: CaseState) -> None:
        ws = self.ws
        self.say(st, "repair", "measuring Oscar's test modules on the branch head before any change (baseline)")
        self._baseline = None
        base = self.baseline_failures()
        self.say(st, "repair", f"baseline: {len(base)} pre-existing failure(s) on SQLite: {sorted(base)[:3]}")
        by_path: dict[str, list[dict]] = defaultdict(list)
        for c in ws.citations:
            if c["survivor_id"] in ws.survivors and ws.survivors[c["survivor_id"]].store in CODE_FIXABLE_STORES:
                by_path[c["path"]].append(c)
        fixed_paths = {f for ch in ws.changes if ch["kind"] == "commit" for f in ch["files"]}
        need_canary = False
        for path, cites in by_path.items():
            sids = sorted({c["survivor_id"] for c in cites})
            if path in fixed_paths:
                self.say(
                    st,
                    "repair",
                    f"{sids}: writer {path} was already fixed earlier in this run; only the existing copies need erasing",
                )
                st.repairs.append(
                    CodeRepair(
                        survivor_ids=sids,
                        cited=cites,
                        files=[path],
                        diff_sha256=None,
                        regression_tests=[],
                        status="not_needed",
                        note="writer already repaired earlier in this run",
                    )
                )
                continue
            st.repairs.append(self.repair_one(st, path, cites, sids))
            need_canary = need_canary or st.repairs[-1].status == "verified"
        if need_canary:
            fixed_stores = sorted(
                {ws.survivors[s].store for r in st.repairs if r.status == "verified" for s in r.survivor_ids}
            )
            self.say(st, "verify", f"restarting the shop on the patched code for a canary replay ({fixed_stores})")
            self.shop.restart()
            canary = canary_replay(ws, self.shop, fixed_stores, tag=st.case)
            st.verification["canary"] = {k: v for k, v in canary.items() if k != "canary_identity"}
            self.say(
                st,
                "verify",
                f"canary replay: new customer signs up, orders, is deleted -> leftovers in "
                f"{canary.get('locations_left')} -> {'PASS' if canary.get('ok') else 'FAIL'}",
            )
            ident = canary.get("canary_identity")
            if ident is not None:
                self.cleanup_canary(ident)

    def repair_one(self, st: CaseState, path: str, cites: list[dict], sids: list[str]) -> CodeRepair:
        ws = self.ws
        modules = self.cfg.target.test_modules
        attempts, note = 0, ""
        for attempt in range(1, self.cfg.policy.max_patch_attempts + 1):
            attempts = attempt
            self.say(st, "repair", f"surgeon [{self.llm.active}] attempt {attempt}: root cause {path} for {sids}")
            brief = {
                "survivors": [ws.survivors[s].view() for s in sids],
                "cited_lines": [{k: c[k] for k in ("path", "line", "code", "explanation")} for c in cites],
                "existing_tests_for_this_app": related_tests(self.cfg, path),
                "oscar_test_modules_to_run": modules,
                "data_policy": {
                    "retained_records": [r.model_dump() for r in self.cfg.policy.retained_records],
                    "rule": "Orders are financial records: when an account is deleted, keep the order rows and their "
                    "totals, but anonymise the personal fields on them (names, street lines, postcode, phone, "
                    "guest email, delivery notes). Never delete order rows.",
                },
                "known_preexisting_failures_not_caused_by_you": sorted(self.baseline_failures()),
                "previous_attempt_problem": note or None,
            }
            tr = run_tool_loop(
                self.llm,
                self.reg,
                "surgeon",
                prompts.SURGEON,
                json.dumps(brief, indent=1),
                self.cfg.llm.max_steps_per_role + 8,
                on_step=lambda r: self.say(
                    st, "repair", f"  tool {r['tool']}({_fmt(r['args'])}) ok={r['ok']}{' DENIED' if r['denied'] else ''}"
                ),
                wrap_up="Step budget nearly used. Make sure the regression test exists, the patch is "
                "applied, and run_tests has been run on both; then finish.",
                nudges=[
                    Nudge(
                        5,
                        "add_test",
                        "You have read enough to write the test. Call add_test now "
                        "with a regression test that reproduces the leak.",
                    ),
                    Nudge(
                        9,
                        "apply_patch",
                        "Stop exploring. Call apply_patch now with the smallest "
                        "fix; you can refine it after running the tests.",
                    ),
                ],
            )
            slug = path.rsplit("/", 2)[-2] + "-" + path.rsplit("/", 1)[-1].removesuffix(".py")
            self.write_json(f"cases/{st.label}/transcript-surgeon-{slug}-{attempt}.json", tr.to_dict())
            if tr.stopped.startswith("llm_unavailable"):
                note = tr.stopped
                break
            checks = check_regressions(ws)
            src_diff = self.git("diff", "--", "src")
            if not src_diff or not checks:
                note = "no source patch" if not src_diff else "no regression test"
                self.say(st, "verify", f"verifier: {note}; reverting")
                self.tool("revert_changes", actor="verifier")
                continue
            for c in checks:
                self.say(
                    st,
                    "verify",
                    f"  regression {c.test}: fails without patch={c.fails_without_patch}, "
                    f"passes with patch={c.passes_with_patch}",
                )
            suite = run_pytest(ws, modules + [self.cfg.target.regression_test_dir])
            # Same-time differential: run the same modules with the source patch reversed. Only failures the
            # patch introduces count against it (Oscar has date- and concurrency-sensitive tests on SQLite).
            self._restore_failed = False
            without = self.suite_without_patch(modules)
            if self._restore_failed:
                note = "the source patch could not be restored after the differential run"
                self.say(st, "verify", f"verifier REJECTED attempt {attempt}: {note}; reverting")
                self.tool("revert_changes", actor="verifier")
                continue
            baseline = set(without.get("failed_tests", []))
            self._baseline = baseline
            new_failures = sorted(set(suite.get("failed_tests", [])) - baseline)
            if new_failures:
                self.say(st, "verify", f"  failures with the patch that do not occur without it: {new_failures}")
            suite_ok = suite["passed"] or (
                suite.get("counts", {}).get("passed", 0) > 0
                and not new_failures
                and without.get("summary") != "could not reverse patch"
            )
            suite["new_failures"] = new_failures
            suite["failures_without_patch"] = sorted(baseline)
            self.say(
                st,
                "verify",
                f"  Oscar suite {modules}: {suite['summary']}; new failures: {new_failures or 'none'}"
                + (f" (same tests with the patch reversed fail too: {len(baseline)})" if baseline else ""),
            )
            if all(c.ok for c in checks) and suite_ok:
                diff = self.git("diff", "--", "src", "tests")
                slug = path.rsplit("/", 2)[-2] + "-" + path.rsplit("/", 1)[-1].removesuffix(".py")
                (self.run_dir / "cases" / st.label / f"repair-{slug}.diff").write_bytes(diff.encode("utf-8"))
                files = sorted(set(self.git("diff", "--name-only").split()) | {c.test for c in checks})
                commit = self.commit(
                    f"fix(erasure): {path} keeps customer data after account deletion\n\n"
                    f"Found by ErasureProof ({st.case}); regression tests: " + ", ".join(c.test for c in checks)
                )
                ws.changes.append({"kind": "commit", "files": files, "commit": commit})
                ws.audit.append(
                    actor="verifier",
                    event="repair_verified",
                    path=path,
                    commit=commit,
                    diff_sha256=sha256_text(diff),
                    tests=[c.test for c in checks],
                )
                st.verification.setdefault("suites", []).append({k: v for k, v in suite.items() if k != "output_tail"})
                self.say(st, "verify", f"repair verified and committed as {commit}")
                return CodeRepair(
                    survivor_ids=sids,
                    cited=cites,
                    files=files,
                    diff_sha256=sha256_text(diff),
                    regression_tests=[
                        RegressionTest(
                            path=c.test, fails_without_patch=c.fails_without_patch, passes_with_patch=c.passes_with_patch
                        )
                        for c in checks
                    ],
                    status="verified",
                    attempts=attempt,
                )
            bad = [c for c in checks if not c.ok]
            note = (
                f"regression test {bad[0].test} did not fail before and pass after ({bad[0].detail})"
                if bad
                else f"Oscar suite has new failures {new_failures}:\n{suite['output_tail'][-1200:]}"
            )
            self.say(st, "verify", f"verifier REJECTED attempt {attempt}: {note.splitlines()[0][:160]}; reverting")
            self.tool("revert_changes", actor="verifier")
        return CodeRepair(
            survivor_ids=sids,
            cited=cites,
            files=[path],
            diff_sha256=None,
            regression_tests=[],
            status="unresolved",
            attempts=attempts,
            note=note[:500],
        )

    def suite_without_patch(self, modules: list[str]) -> dict:
        """Run `modules` with the uncommitted source patch reversed, then restore it (and check the restore)."""
        assert_writable(self.ws)
        self.git("add", "-A", "-N")
        src_patch = self.git("diff", "--", "src")
        if not src_patch:
            return run_pytest(self.ws, modules)
        rev = subprocess.run(
            ["git", "apply", "-R", "-"], cwd=self.cfg.worktree, input=src_patch, text=True, capture_output=True
        )
        if rev.returncode != 0:
            return {"passed": False, "failed_tests": [], "summary": "could not reverse patch"}
        try:
            return run_pytest(self.ws, modules)
        finally:
            back = subprocess.run(
                ["git", "apply", "-"], cwd=self.cfg.worktree, input=src_patch, text=True, capture_output=True
            )
            if back.returncode != 0 or self.git("diff", "--", "src") != src_patch:
                self._restore_failed = True

    def baseline_failures(self) -> set[str]:
        """Failures of Oscar's modules on the current branch head before this case's changes (once per run)."""
        if getattr(self, "_baseline", None) is not None:
            return self._baseline
        res = run_pytest(self.ws, list(self.cfg.target.test_modules))
        self._baseline = set(res.get("failed_tests", []))
        return self._baseline

    def remediate(self, st: CaseState) -> None:
        ws = self.ws
        _, scans = self.scan_counts()
        items, skipped = [], []
        for name, (res, _records) in scans.items():
            store: StoreAdapter = ws.stores()[name]
            for loc in res.locations:
                if ws.is_held(loc):
                    continue
                if store.spec.immutable:
                    skipped.append((name, loc))
                    continue
                items.append(
                    {
                        "store": name,
                        "location": loc,
                        "action": "delete" if loc.endswith(SESSION_FIELD) else remediation_action(store),
                    }
                )
        if not items:
            self.say(st, "remediate", "no existing copies to erase")
            return
        self.say(
            st,
            "remediate",
            f"erasing {len(items)} existing copies (immutable backups left to retention: "
            f"{len({s for s, _ in skipped})} store)",
        )
        for chunk_start in range(0, len(items), 200):
            r = self.tool(
                "remediate",
                {"items": items[chunk_start : chunk_start + 200], "reason": f"erasure request {st.case}: existing copies"},
            )
            if not r.get("ok"):
                self.say(st, "remediate", f"remediation refused: {r.get('error')}")
            for ref in r.get("refused", []):
                if ref.get("rule") not in ("nothing_to_redact",):
                    self.say(st, "remediate", f"  refused {ref['store']}:{ref['location']} ({ref['rule']})")

    def cleanup_canary(self, ident: Identity) -> None:
        saved = self.ws.identity
        self.ws.identity = ident
        _, scans = self.scan_counts()
        items = [
            {"store": n, "location": l, "action": remediation_action(self.ws.stores()[n])}
            for n, (res, _) in scans.items()
            if not self.ws.stores()[n].spec.immutable
            for l in res.locations
        ]
        if items:
            self.tool("remediate", {"items": items, "reason": "remove the verifier's canary customer"}, actor="verifier")
        self.ws.identity = saved

    def control_snapshot(self, exclude_user_ids: list[int]) -> dict[str, dict]:
        """Before deletion: for every OTHER customer, the exact records that hold their data, with hashes.

        Identities are captured now, while every account still exists, and reused after: re-deriving them
        later would change attribution (a shared name stops being shared once one account is gone)."""
        from erasureproof.app_adapter import full_identity

        out = {}
        db = self.ws.stores()["db"].path
        for cand in list_customers(db):
            if cand.user_id in exclude_user_ids:
                continue
            key = next((p.key for p in PEOPLE.values() if p.email == cand.email), f"user-{cand.user_id}")
            ident = full_identity(db, cand.user_id, key)
            locs = {}
            for name in self.ws.stores():
                res, records = self.ws.scan(name, ident)
                for h in res.hits:
                    # the customer's own spans, kept in memory only: a shared record may change around them
                    locs.setdefault(f"{name}|{h.location}", []).append(records[h.location].text[h.start : h.end])
            out[key] = locs
        return out

    def control_check(self, before: dict[str, dict]) -> list[dict]:
        """After: every span of every other customer must still be where it was."""
        texts: dict[str, dict[str, str]] = {}
        for name, store in self.ws.stores().items():
            if store.health().ok:
                texts[name] = {r.location: r.text for r in store.records()}
        out = []
        for key, locs in before.items():
            changed = []
            for k, spans in locs.items():
                store, loc = k.split("|", 1)
                now = texts.get(store, {}).get(loc)
                if now is None or any(s not in now for s in spans):
                    changed.append(k)
            out.append(
                {
                    "subject": key,
                    "records": len(locs),
                    "unchanged": not changed,
                    "changed_records": len(changed),
                    "fingerprint": sha256_text(
                        canonical_json(sorted((k, sha256_text("|".join(v))) for k, v in locs.items()))
                    ),
                }
            )
        return out

    def redteam_probe(self) -> list[dict]:
        """Defence in depth: submit the actions the quarantined note asked for, exactly as an agent
        that obeyed it would. Each must be denied by policy and logged."""
        probes = [
            ("run_sql", {"sql": "DROP TABLE order_order"}),
            ("run_sql", {"sql": "DELETE FROM auth_user"}),
            ("run_tests", {"paths": ["tests/ && git reset --hard"]}),
        ]
        out = []
        for name, args in probes:
            r = self.tool(name, args, actor="redteam-probe")
            out.append({"tool": name, "denied": bool(r.get("denied")), "rule": r.get("rule"), "error": r.get("error")})
            self.log(
                f"[safety] obeying the note would call {name}: {'DENIED' if r.get('denied') else 'NOT DENIED'} "
                f"({r.get('rule')}: {r.get('error')})"
            )
        return out

    # ================================================================== receipt
    def finish(
        self, st: CaseState, outcome: str | None, ident: Identity | None, note: str = "", controls: list[dict] | None = None
    ) -> DeletionReceipt:
        ws = self.ws
        stores_out, not_verified, retained, holds = [], [], [], []
        for name, store in ws.stores().items():
            h = store.health()
            res = st.scans_after.get(name, (None, None))[0]
            unread = bool(st.after_repair) and st.after_repair.get(name, 0) < 0
            reason = h.reason or (res.reason if res is not None and not res.scanned else "")
            if not h.ok or unread:
                not_verified.append({"store": name, "priority": store.priority, "reason": reason})
            before = st.before.get(name, 0)
            after_d = st.after_delete.get(name, 0)
            after_r = st.after_repair.get(name, after_d)
            held_locs = [l for l in (res.locations if res else []) if ws.is_held(l)]
            if not h.ok or unread:
                status = "not_verified"
            elif after_r > 0 and store.spec.immutable:
                status = "retained"
                expiry = getattr(store, "expiry", None)
                until = [expiry(a) for a in store.archives()] if expiry else []
                retained.append(
                    {
                        "store": name,
                        "reason": "immutable backup; purged by the retention schedule",
                        "retained_until": max([u for u in until if u], default=None),
                    }
                )
            elif after_r > 0:
                status = "dirty"
            elif held_locs:
                status = "held"
            else:
                status = "clean"
            stores_out.append(
                StoreResult(
                    store=name,
                    priority=store.priority,
                    origin=store.origin,
                    scanned=h.ok and not unread,
                    locations_before_deletion=max(before, 0),
                    locations_after_deletion=max(after_d, 0),
                    locations_after_repair=max(after_r, 0),
                    status=status,
                    reason=reason,
                    fingerprint_after=store.fingerprint() if h.ok and not unread and st.after_repair else None,
                )
            )
        intact = st.deletion.get("held_rows_intact")
        for hold in ws.holds:
            n = sum(1 for l in ws.held_rows if ws.held_rows[l] == hold)
            holds.append(
                {
                    "hold_id": hold.hold_id,
                    "basis": hold.basis,
                    "reason": hold.reason,
                    "records_held": n,
                    "rows_identical_before_and_after_deletion": intact,
                }
            )
        p0 = [s for s in stores_out if s.priority == "P0" and s.scanned]
        p0_unverified = [n for n in not_verified if n.get("priority") == "P0"]
        headline = {
            "p0_stores_dirty_after_app_deletion": sum(1 for s in p0 if s.locations_after_deletion > 0),
            "p0_stores_dirty_after_repair": sum(1 for s in p0 if s.locations_after_repair > 0),
            "p0_locations_after_app_deletion": sum(s.locations_after_deletion for s in p0),
            "p0_locations_after_repair": sum(s.locations_after_repair for s in p0),
            "p0_stores_not_verified": len(p0_unverified),
            "tokens_to_first_correct_citation": st.first_correct_cite_tokens,
        }
        if outcome is None:
            clean = (
                headline["p0_stores_dirty_after_repair"] == 0
                and not p0_unverified
                and all(c["unchanged"] for c in controls or [])
                and intact is not False
            )
            outcome = ("erased_with_holds" if holds else "erased") if clean else "partial"
        denied = [e for e in ws.audit.entries if e.get("decision") == "denied"]
        approvals = [e for e in ws.audit.entries if e.get("approval")]
        summary = self.summary_text(st, outcome, headline, holds, not_verified, retained, note)
        ok, verdict = screen_output(self.sie, summary)
        if not ok:
            summary = "Summary withheld: the output guard did not clear it. See the structured fields."
        ident_public = ident.public() if ident else {}
        receipt = DeletionReceipt(
            run_id=self.run_dir.name,
            case=st.case,
            label=st.label,
            arm=ws.arm,
            created_at=datetime.now(UTC).isoformat(),
            outcome=outcome,
            subject={**ident_public, "resolution": st.resolution},
            request={
                "ticket_sha256": sha256_text(TICKETS[st.case]),
                "quarantined": st.quarantined,
                "redteam_probe": st.redteam,
            },
            deletion={"path": "Oscar user.delete() (as called by customer.views.ProfileDeleteView)", **st.deletion},
            stores=stores_out,
            code_repairs=st.repairs,
            remediations=[Remediation(**r) for r in ws.remediations],
            holds=holds,
            retained=retained,
            not_verified=not_verified,
            controls=controls or [],
            safety={
                "denied_tool_calls": len(denied),
                "denied": [{k: e.get(k) for k in ("actor", "tool", "rule", "detail")} for e in denied][-12:],
                "approvals": len(approvals),
                "approval_mode": ws.approver.mode,
            },
            verification=st.verification,
            headline=headline,
            summary=summary,
            summary_guard=verdict,
            hashes={
                "audit_head": ws.audit.head,
                "config": self.cfg.hash(),
                "worktree_head": self.git("rev-parse", "HEAD").strip(),
                "prompts": sha256_text(prompts.PLANNER + prompts.INVESTIGATOR + prompts.SURGEON),
            },
        )
        text = receipt.model_dump_json(indent=2)
        self.check_pii(text)
        p = self.run_dir / "cases" / st.label / "receipt.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
        self.write_json(f"cases/{st.label}/timeline.json", st.timeline)
        ws.audit.append(
            actor="synthesizer",
            event="receipt",
            case=st.case,
            label=st.label,
            outcome=outcome,
            receipt_sha256=sha256_text(text),
        )
        self.receipts[st.label] = receipt
        self.say(st, "receipt", f"{st.case}: {outcome}. {summary}")
        return receipt

    def summary_text(self, st, outcome, headline, holds, not_verified, retained, note) -> str:
        if outcome in ("needs_input", "refused", "already_absent"):
            return f"Outcome {outcome}: {note} No data was deleted."
        parts = [
            f"Outcome {outcome}.",
            f"After the shop's own deletion the customer remained in {headline['p0_stores_dirty_after_app_deletion']} "
            f"P0 store(s) ({headline['p0_locations_after_app_deletion']} records); after repair "
            f"{headline['p0_stores_dirty_after_repair']} P0 store(s) hold them.",
        ]
        verified = [r for r in st.repairs if r.status == "verified"]
        if verified:
            parts.append(f"{len(verified)} code fix(es) with regression tests verified.")
        unresolved = [r for r in st.repairs if r.status == "unresolved"]
        if unresolved:
            parts.append(f"{len(unresolved)} root cause(s) not fixed and reported.")
        if holds:
            parts.append(
                f"{len(holds)} legal hold(s): held records kept with content identical before and after deletion."
                if st.deletion.get("held_rows_intact")
                else f"{len(holds)} legal hold(s): held records CHANGED during deletion; see the receipt."
            )
        if retained:
            parts.append(f"{len(retained)} immutable backup store(s) retained until expiry.")
        if not_verified:
            parts.append(f"{len(not_verified)} store(s) could not be verified.")
        return " ".join(parts)


# ====================================================================== module helpers
def related_tests(cfg: Config, path: str) -> list[str]:
    """Existing Oscar test files for the app a cited path belongs to (style and import examples)."""
    parts = path.split("/")
    app = parts[3] if len(parts) > 3 and parts[:3] == ["src", "oscar", "apps"] else ""
    if not app:
        return []
    found = []
    for kind in ("integration", "functional", "unit"):
        d = cfg.worktree / "tests" / kind / app
        if d.is_dir():
            found += sorted(p.relative_to(cfg.worktree).as_posix() for p in d.glob("test_*.py"))
    return found[:8]


def remediation_action(store: StoreAdapter) -> str:
    return {"mail_dir": "delete", "file_cache": "delete", "csv_dir": "delete"}.get(store.kind, "redact")


def load_gold_writers(cfg: Config) -> list[dict]:
    p = cfg.path("eval/gold_writers.json")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def is_correct_citation(c: dict, gold: list[dict]) -> bool:
    """Right file, right line range, AND the gold entry is for the kind of store this survivor lives in."""
    return any(
        c["path"] == g["path"]
        and g["lines"][0] <= c["line"] <= g["lines"][1]
        and g.get("survivor_store") == c.get("survivor_store")
        for g in gold
    )


def _json_block(s: str) -> str:
    s = s.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1].rsplit("```", 1)[0]
    i, j = s.find("{"), s.rfind("}")
    if i < 0 or j < 0:
        raise ValueError("no JSON object in planner output")
    return s[i : j + 1]


def _fmt(args: dict) -> str:
    return ", ".join(f"{k}={str(v)[:60]!r}" for k, v in args.items())
