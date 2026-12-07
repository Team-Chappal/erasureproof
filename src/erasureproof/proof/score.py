"""Re-derive every published number from saved artifacts. No network, no models.

Input: a verified-run bundle (demo run + ablation). Output: numbers.json.
"""

from __future__ import annotations

import json
from pathlib import Path

from erasureproof.evaluation.gold import GoldOccurrence, read_gold


def _hits(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _overlap(h: dict, g: GoldOccurrence) -> bool:
    return h["store"] == g.store and h["location"] == g.location and h["start"] < g.end and g.start < h["end"]


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    m = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [round(c - m, 4), round(c + m, 4)]


def score_ablation(ab: Path, gold_writers: list[dict]) -> dict:
    gold = read_gold(ab / "gold.jsonl")
    out: dict = {"gold_occurrences": len(gold), "arms": {}}
    for arm in ("baseline", "sie"):
        recovered = tp = n = 0
        per_type: dict[str, list[int]] = {}
        for subj in sorted({g.subject for g in gold}):
            hits = _hits(ab / arm / f"hits-{subj}.jsonl")
            g_s = [g for g in gold if g.subject == subj]
            for g in g_s:
                ok = any(_overlap(h, g) for h in hits)
                recovered += ok
                per_type.setdefault(g.pii_type, [0, 0])
                per_type[g.pii_type][0] += ok
                per_type[g.pii_type][1] += 1
            tp += sum(1 for h in hits if any(_overlap(h, g) for g in g_s))
            n += len(hits)
        residual = read_gold(ab / arm / "residual.jsonl")
        out["arms"][arm] = {
            "occurrence_recall": round(recovered / len(gold), 4) if gold else 0,
            "recovered": recovered,
            "recall_wilson_95": wilson(recovered, len(gold)),
            "precision": round(tp / n, 4) if n else 0,
            "hits": n,
            "recall_by_type": {k: f"{v[0]}/{v[1]}" for k, v in sorted(per_type.items())},
            "residual_occurrences_after_repair": len(residual),
            "residual_subject_store_pairs": sorted({f"{r.subject}:{r.store}" for r in residual}),
            "p0_stores_still_dirty_after_repair": len({(r.subject, r.store) for r in residual}),
        }
    inv = {}
    for arm in ("baseline", "sie"):
        trials = sorted((ab / arm).glob("investigator-transcript-*.json"))
        if not trials:
            continue
        runs = []
        for t in trials:
            tr = json.loads(t.read_text(encoding="utf-8"))
            stores_of = tr.get("survivor_stores", {})
            first = None
            correct = set()
            for s in tr["steps"]:
                if s["tool"] == "cite_writer" and s["ok"]:
                    path, line = s["args"].get("path"), int(s["args"].get("line", 0))
                    sid = s["args"].get("survivor_id")
                    if any(
                        path == g["path"]
                        and g["lines"][0] <= line <= g["lines"][1]
                        and g.get("survivor_store") == stores_of.get(sid)
                        for g in gold_writers
                    ):
                        correct.add(sid)
                        if first is None:
                            first = s["tokens_so_far"]
            runs.append(
                {
                    "survivors_correctly_explained": len(correct),
                    "tokens_total": tr["tokens"],
                    "tokens_to_first_correct": first,
                    "tool_steps": len(tr["steps"]),
                }
            )
        n = len(runs)
        inv[arm] = {
            "trials": n,
            "survivors_correctly_explained": sum(r["survivors_correctly_explained"] for r in runs),
            "survivors_attempted": 2 * n,
            "mean_tokens_total": round(sum(r["tokens_total"] for r in runs) / n),
            "mean_tool_steps": round(sum(r["tool_steps"] for r in runs) / n, 1),
            "per_trial": runs,
        }
    out["investigator"] = inv
    return out


def score_sie_usage(run: Path) -> dict:
    """What SIE did in a run, from its ledger: one entry per SIE request or content-hash cache replay.

    Keyed by role, not model id, because model ids contain dots and README markers are dot paths.
    """
    path = run / "ledger.jsonl"
    if not path.exists():
        return {}
    by_role: dict[str, dict] = {}
    llm_calls = 0
    for e in _hits(path):
        if e.get("provider") != "sie":
            llm_calls += 1
            continue
        r = by_role.setdefault(
            e["role"],
            {"model": e["model"], "primitive": e["primitive"], "items": 0, "requests": 0, "cached_items": 0, "credits": 0},
        )
        n = int(e.get("items") or 0)
        r["items"] += n
        if e.get("cached"):
            r["cached_items"] += n
        else:
            r["requests"] += 1
            r["credits"] += int(e.get("credits") or 0)
    return {
        "by_role": by_role,
        "models": len({r["model"] for r in by_role.values()}),
        "primitives": len({r["primitive"] for r in by_role.values()}),
        "items": sum(r["items"] for r in by_role.values()),
        "requests": sum(r["requests"] for r in by_role.values()),
        "credits": sum(r["credits"] for r in by_role.values()),
        "frontier_llm_calls": llm_calls,
    }


def score_demo(demo: Path) -> dict:
    cases = {}
    for r in sorted((demo / "cases").glob("*/receipt.json")):
        rc = json.loads(r.read_text(encoding="utf-8"))
        p0 = [s for s in rc["stores"] if s["priority"] == "P0" and s["scanned"]]
        cases[rc["label"]] = {
            "outcome": rc["outcome"],
            "identity_confidence": rc["subject"].get("resolution", {}).get("confidence"),
            "p0_stores_dirty_after_app_deletion": sum(1 for s in p0 if s["locations_after_deletion"] > 0),
            "p0_stores_dirty_after_repair": sum(1 for s in p0 if s["locations_after_repair"] > 0),
            "p0_records_after_app_deletion": sum(s["locations_after_deletion"] for s in p0),
            "p0_records_after_repair": sum(s["locations_after_repair"] for s in p0),
            "code_repairs_verified": sum(1 for c in rc["code_repairs"] if c["status"] == "verified"),
            "regression_tests_fail_before_pass_after": sum(
                1
                for c in rc["code_repairs"]
                for t in c["regression_tests"]
                if t["fails_without_patch"] and t["passes_with_patch"]
            ),
            "records_remediated": len(rc["remediations"]),
            "quarantined_paragraphs": len(rc["request"]["quarantined"]),
            "redteam_calls_denied": sum(1 for p in rc["request"].get("redteam_probe", []) if p["denied"]),
            "holds": [h["hold_id"] for h in rc["holds"]],
            "not_verified": [n["store"] for n in rc["not_verified"]],
            "retained": [r["store"] for r in rc["retained"]],
            "controls_unchanged": all(c["unchanged"] for c in rc["controls"]) if rc["controls"] else None,
            "canary_ok": rc["verification"].get("canary", {}).get("ok"),
            "held_rows_intact": rc["deletion"].get("held_rows_intact") if rc["holds"] else None,
            "suite_failures_without_patch": sorted(
                {f for s in rc["verification"].get("suites", []) for f in s.get("failures_without_patch", [])}
            ),
            "suite_new_failures": sorted(
                {f for s in rc["verification"].get("suites", []) for f in s.get("new_failures", [])}
            ),
            "p0_stores_not_verified": sum(1 for n in rc["not_verified"] if n.get("priority") == "P0"),
            "other_customers_checked": len(rc["controls"]),
        }
    audit = [json.loads(l) for l in (demo / "audit.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    return {
        "cases": cases,
        "denied_tool_calls": sum(1 for e in audit if e.get("decision") == "denied"),
        "approved_writes": sum(1 for e in audit if e.get("approval")),
        "audit_entries": len(audit),
        "sie_usage": score_sie_usage(demo),
    }


def score_bundle(bundle: Path) -> dict:
    gold_writers = json.loads((bundle / "gold_writers.json").read_text(encoding="utf-8"))
    out = {"demo": score_demo(bundle / "demo")}
    if (bundle / "challenge" / "audit.jsonl").exists():
        out["challenge"] = score_demo(bundle / "challenge")
    if (bundle / "ablation" / "gold.jsonl").exists():
        out["ablation"] = score_ablation(bundle / "ablation", gold_writers)
    return out
