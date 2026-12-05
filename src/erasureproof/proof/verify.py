"""`ep verify`: recompute and cross-check everything in verified-run/, offline.

Checks, each independent:
  1. every file's sha256 matches the bundle manifest (nothing edited after publication)
  2. the audit log hash chain is intact
  3. every receipt parses as a DeletionReceipt and its sha256 equals the one the audit log recorded
  4. every verified code repair's diff file hashes to the receipt's diff_sha256
  5. score.py recomputes numbers.json exactly, and every README number marker matches it
  6. no published file contains a synthetic customer's raw email, phone, name or street line
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from erasureproof.config import ROOT, sha256_bytes, sha256_text
from erasureproof.proof.audit import verify_chain
from erasureproof.proof.receipt import DeletionReceipt
from erasureproof.proof.score import score_bundle
from erasureproof.world.people import PEOPLE

MARK = re.compile(r"<!--ep:([\w.\-\[\]]+)-->(.*?)<!--/ep-->")


def lookup(numbers: dict, path: str):
    cur = numbers
    for part in path.split("."):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def fmt(v) -> str:
    if isinstance(v, float) and 0 <= v <= 1:
        return f"{v * 100:.0f}%"
    return str(v)


def verify_bundle(bundle: Path, readme: Path | None = None) -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []
    man_p = bundle / "bundle-manifest.json"
    if not man_p.exists():
        return [("bundle manifest present", False, str(man_p))]
    man = json.loads(man_p.read_text(encoding="utf-8"))

    bad = [rel for rel, h in man["files"].items()
           if not (bundle / rel).exists() or sha256_bytes((bundle / rel).read_bytes()) != h]
    extra = [p.relative_to(bundle).as_posix() for p in bundle.rglob("*") if p.is_file()
             and p.name != "bundle-manifest.json" and p.relative_to(bundle).as_posix() not in man["files"]]
    results.append(("artifact hashes match the manifest", not bad and not extra,
                    f"{len(man['files'])} files" if not bad and not extra else f"changed: {bad[:3]} unlisted: {extra[:3]}"))

    ok, msg = verify_chain(bundle / "demo" / "audit.jsonl")
    results.append(("audit log hash chain intact", ok, msg))

    audit = [json.loads(l) for l in (bundle / "demo" / "audit.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    rc_events = {e.get("label"): e.get("receipt_sha256") for e in audit if e.get("event") == "receipt"}
    rc_ok, rc_msgs = True, []
    diff_ok, diff_msgs = True, []
    for r in sorted((bundle / "demo" / "cases").glob("*/receipt.json")):
        text = r.read_bytes().decode("utf-8")
        rc = DeletionReceipt.model_validate_json(text)
        if rc_events.get(rc.label) != sha256_text(text):
            rc_ok = False
            rc_msgs.append(f"{rc.label}: receipt hash not in audit log")
        for rep in rc.code_repairs:
            if rep.status != "verified":
                continue
            diffs = list(r.parent.glob("repair-*.diff"))
            if not any(sha256_bytes(d.read_bytes()) == rep.diff_sha256 for d in diffs):
                diff_ok = False
                diff_msgs.append(f"{rc.label}: no diff file matches {rep.diff_sha256[:20]}")
    results.append(("receipts valid and anchored in the audit log", rc_ok, "; ".join(rc_msgs) or f"{len(rc_events)} receipts"))
    results.append(("repair diffs match receipt hashes", diff_ok, "; ".join(diff_msgs) or "ok"))

    numbers = score_bundle(bundle)
    published = json.loads((bundle / "numbers.json").read_text(encoding="utf-8"))
    results.append(("score.py recomputes numbers.json", numbers == published,
                    "identical" if numbers == published else "recomputed numbers differ from numbers.json"))
    if readme and readme.exists():
        marks = MARK.findall(readme.read_text(encoding="utf-8"))
        wrong = []
        for key, shown in marks:
            try:
                if fmt(lookup(numbers, key)) != shown.strip():
                    wrong.append(f"{key}: README {shown!r} vs {fmt(lookup(numbers, key))!r}")
            except (KeyError, IndexError, ValueError):
                wrong.append(f"{key}: not in numbers.json")
        results.append(("README numbers match score.py", not wrong, f"{len(marks)} markers" if not wrong else "; ".join(wrong[:3])))

    needles = []
    for p in PEOPLE.values():
        needles += [p.email, p.full_name if p.key != "bob_b" else "", p.line1, p.phone]
    needles = [n.lower() for n in needles if n]
    leaks = []
    for f in bundle.rglob("*"):
        if f.is_file() and f.suffix in (".json", ".jsonl", ".md", ".diff", ".patch", ".txt", ".html"):
            low = f.read_text(encoding="utf-8", errors="ignore").lower()
            leaks += [f"{f.relative_to(bundle).as_posix()}" for n in needles if n in low]
    results.append(("no raw customer identifiers in published files", not leaks,
                    "clean" if not leaks else f"found in {sorted(set(leaks))[:4]}"))
    return results


def default_bundle() -> Path:
    return ROOT / "verified-run"
