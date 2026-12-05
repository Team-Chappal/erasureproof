"""With-SIE vs without-SIE, on the same live snapshot.

1. Fresh world; the undeclared warehouse export is dropped in (hold-out store, unseen by detectors).
2. Alice, Bob A and Carol are traced, then deleted through Oscar's own (unpatched) deletion code.
3. The post-deletion stores are snapshotted and the oracle writes the gold set (hashed) BEFORE any detector runs.
4. Each arm scans a private copy, is scored against gold, then erases what it found with the same
   remediation rules. The oracle re-scans the arm's copy: whatever gold is left is what that arm would ship.
5. The investigator (same LLM, same prompt, same survivors) traces survivors to code with each arm's
   code search; tokens to the first correct citation are recorded.
Raw artifacts (gold, hits, residual) are saved so `score.py` can recompute every number offline.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import asdict
from pathlib import Path

from erasureproof.app_adapter import full_identity, list_customers
from erasureproof.config import Config, canonical_json, sha256_text
from erasureproof.detect.hits import Hit
from erasureproof.detect.identity import Identity
from erasureproof.detect.scan import get_detector, scan_store
from erasureproof.evaluation.gold import GoldOccurrence, oracle, write_gold
from erasureproof.policy.holds import held_row_keys, load_holds
from erasureproof.sie.client import Sie
from erasureproof.stores.base import ERASED, StoreAdapter
from erasureproof.stores.registry import discover_stores
from erasureproof.stores.sqlite_store import SESSION_FIELD
from erasureproof.workspace import redact
from erasureproof.world.build import build_world, load_world
from erasureproof.world.people import PEOPLE
from erasureproof.world.surprise import drop_surprise
from erasureproof.world.target import run_django_script

SUBJECTS = ("alice", "bob_a", "carol")


def cfg_for_root(cfg: Config, root: Path) -> Config:
    """The same config with every store path moved under `root` (a copy of the stores folder)."""
    base = cfg.stores_path.as_posix()

    def move(p: str | None) -> str | None:
        if p is None:
            return None
        full = cfg.path(p).as_posix()
        return (root / full[len(base) + 1 :]).as_posix() if full.startswith(base) else p

    stores = {n: s.model_copy(update={"path": move(s.path)}) for n, s in cfg.stores.items()}
    disc = {k: move(v) for k, v in cfg.discovery.items()}
    pol = cfg.policy.model_copy(update={"holds_register": move(cfg.policy.holds_register)})
    return cfg.model_copy(update={"stores": stores, "discovery": disc, "policy": pol, "stores_dir": root.as_posix()})


def is_p0_mutable(store: StoreAdapter) -> bool:
    return store.priority == "P0" and not store.spec.immutable and store.health().ok


def remediate_hits(stores: dict[str, StoreAdapter], hits: list[Hit], held: dict) -> None:
    """The same rules the agent uses: delete mail/cache/csv rows, redact everything else, never touch holds."""
    by_loc: dict[tuple[str, str], list[Hit]] = {}
    for h in hits:
        by_loc.setdefault((h.store, h.location), []).append(h)
    for (name, loc), hs in by_loc.items():
        st = stores[name]
        if not is_p0_mutable(st) or ":".join(loc.split(":")[:2]) in held:
            continue
        try:
            if st.kind in ("mail_dir", "file_cache", "csv_dir") or loc.endswith(SESSION_FIELD):
                st.delete(loc)
            else:
                rec = next(r for r in st.records() if r.location == loc)
                covered = all(h.start == 0 and h.end >= len(rec.text.rstrip()) for h in hs)
                st.rewrite(loc, ERASED if covered else redact(rec.text, hs, ERASED))
        except Exception:
            continue


def match(hits: list[Hit], gold: list[GoldOccurrence]) -> tuple[int, int, int]:
    """(gold recovered, hits that match gold, total hits)."""
    recovered = 0
    for g in gold:
        if any(h.store == g.store and h.location == g.location and h.start < g.end and g.start < h.end for h in hits):
            recovered += 1
    tp = sum(
        1
        for h in hits
        if any(h.store == g.store and h.location == g.location and h.start < g.end and g.start < h.end for g in gold)
    )
    return recovered, tp, len(hits)


def run_ablation(cfg: Config, out: Path, log=print, investigator: bool = True) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    log("ablation: fresh world + undeclared warehouse export (hold-out store)")
    build_world(cfg, "erasureproof/ablation", log=lambda m: None)
    drop_surprise(cfg)
    db = cfg.stores_path / "oscar.sqlite"
    idents: dict[str, Identity] = {}
    for key in SUBJECTS:
        cand = next(c for c in list_customers(db) if c.email == PEOPLE[key].email)
        idents[key] = full_identity(db, cand.user_id, key)
    holds = {k: load_holds(cfg.path(cfg.policy.holds_register), i) for k, i in idents.items()}
    held = {k: held_row_keys(db, h) for k, h in holds.items()}
    for key, ident in idents.items():
        log(f"ablation: Oscar deletion for {key}")
        r = run_django_script(cfg, "erasureproof.world.erase", str(ident.user_ids[0]))
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-800:])

    orders = load_world(cfg)["orders"]
    snap = out / "snapshot"
    if snap.exists():
        shutil.rmtree(snap)
    shutil.copytree(cfg.stores_path, snap)
    snap_stores = discover_stores(cfg_for_root(cfg, snap))
    gold: list[GoldOccurrence] = []
    for key in SUBJECTS:
        gold += oracle(snap_stores, key, orders)
    gold_hash = write_gold(out / "gold.jsonl", gold)
    log(f"ablation: gold set frozen: {len(gold)} occurrences, {gold_hash[:23]}...")

    sie = Sie(cfg)
    result: dict = {"gold_sha256": gold_hash, "gold_occurrences": len(gold), "subjects": list(SUBJECTS), "arms": {}}
    for arm in ("baseline", "sie"):
        arm_root = out / arm / "stores"
        if arm_root.parent.exists():
            shutil.rmtree(arm_root.parent)
        shutil.copytree(snap, arm_root)
        acfg = cfg_for_root(cfg, arm_root)
        stores = discover_stores(acfg)
        detector = get_detector(arm, sie)
        hits_by: dict[str, list[Hit]] = {}
        per_subject: dict = {}
        # 1. detect every subject on the untouched copy, so no subject is scored on data already erased for another
        for key in SUBJECTS:
            hits = []
            for _name, st in stores.items():
                if st.health().ok:
                    res = scan_store(st, idents[key], detector)
                    hits += res.hits
            g = [x for x in gold if x.subject == key]
            rec, tp, n = match(hits, g)
            per_subject[key] = {"gold": len(g), "recovered": rec, "hits": n, "true_hits": tp}
            hits_by[key] = hits
            (out / arm).mkdir(parents=True, exist_ok=True)
            with open(out / arm / f"hits-{key}.jsonl", "w", encoding="utf-8") as fh:
                for h in hits:
                    fh.write(canonical_json(asdict(h)) + "\n")
        # 2. then erase what this arm found, with the agent's remediation rules
        for key in SUBJECTS:
            remediate_hits(stores, hits_by[key], held[key])
        residual: list[GoldOccurrence] = []
        stores_after = discover_stores(acfg)
        for key in SUBJECTS:
            residual += [
                x
                for x in oracle(stores_after, key, orders)
                if is_p0_mutable(stores_after[x.store]) and ":".join(x.location.split(":")[:2]) not in held[key]
            ]
        write_gold(out / arm / "residual.jsonl", residual)
        result["arms"][arm] = {
            "per_subject": per_subject,
            "residual_occurrences": len(residual),
            "residual_stores": sorted({(r.subject, r.store) for r in residual}),
        }
        log(
            f"ablation [{arm}]: recovered {sum(v['recovered'] for v in per_subject.values())}/{len(gold)}, "
            f"residual after repair {len(residual)} in {sorted({r.store for r in residual})}"
        )

    if investigator:
        result["investigator"] = investigator_ablation(cfg, out, log)
    (out / "compare.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    return result


def investigator_ablation(cfg: Config, out: Path, log, trials: int = 3) -> dict:
    """Same LLM, prompt and survivors; only the code-search arm changes. Repeated, because one LLM run is noise."""
    from erasureproof.orchestrator import load_gold_writers
    from erasureproof.workspace import Survivor

    gold = load_gold_writers(cfg)
    survivors = {
        "S01": Survivor("S01", "app_log", "app.jsonl:3", "message", ["email"], "message=Sending email to [EMAIL]"),
        "S02": Survivor(
            "S02",
            "db",
            "order_shippingaddress:1",
            "first_name,last_name,line1,phone_number,postcode",
            ["address", "name", "phone", "postcode"],
            "first_name=[NAME] | last_name=[NAME] | line1=[ADDRESS] | phone_number=[PHONE] | postcode=[POSTCODE]",
        ),
    }
    res: dict = {"baseline": [], "sie": []}
    for trial in range(1, trials + 1):
        for arm in ("baseline", "sie"):  # interleaved, so provider load drifts evenly across arms
            res[arm].append(_investigate_once(cfg, out, log, arm, trial, survivors, gold))
    for arm in ("baseline", "sie"):
        log(f"ablation investigator [{arm}]: {[r['survivors_correctly_explained'] for r in res[arm]]} of 2 per trial")
    return res


def _investigate_once(cfg, out, log, arm, trial, survivors, gold) -> dict:
    from erasureproof.agents import prompts
    from erasureproof.agents.loop import run_tool_loop
    from erasureproof.llm import Llm
    from erasureproof.orchestrator import is_correct_citation
    from erasureproof.policy.approval import Approver
    from erasureproof.proof.audit import AuditLog
    from erasureproof.proof.ledger import Ledger, use_ledger
    from erasureproof.tools.handlers import build_registry
    from erasureproof.workspace import Workspace

    ledger = Ledger(out / arm / f"investigator-ledger-{trial}.jsonl")
    use_ledger(ledger)
    sie = Sie(cfg)
    ws = Workspace(
        cfg=cfg,
        sie=sie,
        arm=arm,
        run_dir=out / arm,
        audit=AuditLog(out / arm / f"investigator-audit-{trial}.jsonl"),
        ledger=ledger,
        approver=Approver("deny"),
        case="ablation",
    )
    ws.survivors = dict(survivors)
    reg = build_registry(ws)
    llm = Llm(cfg, sie)
    first = {"tokens": None, "steps": None}

    def on_step(rec, ws=ws, llm=llm, first=first):
        if (
            first["tokens"] is None
            and rec["tool"] == "cite_writer"
            and rec["ok"]
            and is_correct_citation(ws.citations[-1], gold)
        ):
            first["tokens"], first["steps"] = llm.tokens_used, rec["step"]

    tr = run_tool_loop(
        llm,
        reg,
        "investigator",
        prompts.INVESTIGATOR,
        "Survivors to explain:\n" + json.dumps([s.view() for s in survivors.values()], indent=1),
        cfg.llm.max_steps_per_role + 4,
        on_step=on_step,
        stop_when=lambda ws=ws: {c["survivor_id"] for c in ws.citations} >= set(survivors),
        wrap_up="Step budget nearly used. Call cite_writer now for every survivor not yet cited.",
    )
    correct = sum(1 for c in ws.citations if is_correct_citation(c, gold))
    result = {
        "trial": trial,
        "tokens_total": tr.tokens,
        "steps": len(tr.steps),
        "tokens_to_first_correct": first["tokens"],
        "steps_to_first_correct": first["steps"],
        "citations": len(ws.citations),
        "correct_citations": correct,
        "survivors_correctly_explained": len({c["survivor_id"] for c in ws.citations if is_correct_citation(c, gold)}),
        "model": llm.active,
    }
    (out / arm / f"investigator-transcript-{trial}.json").write_text(
        json.dumps(tr.to_dict() | {"survivor_stores": {k: s.store for k, s in survivors.items()}}, indent=2),
        encoding="utf-8",
    )
    log(f"ablation investigator [{arm} #{trial}]: {result}")
    return result


def digest(path: Path) -> str:
    return sha256_text(path.read_text(encoding="utf-8"))
