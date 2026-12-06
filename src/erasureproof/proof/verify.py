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
PIN = re.compile(r"(bundle-manifest sha256: `)(sha256:[0-9a-f]{64}|pending)(`)")
HEAD_PIN = re.compile(r"(audit head: `)(sha256:[0-9a-f]{64}|pending)(`)")


def lookup(numbers: dict, path: str):
    cur = numbers
    for part in path.split("."):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def fmt(v, key: str = "") -> str:
    if isinstance(v, float) and 0 <= v <= 1 and key.rsplit(".", 1)[-1] in ("occurrence_recall", "precision"):
        return f"{v * 100:.1f}%"
    if isinstance(v, int) and abs(v) >= 10000:
        return f"{v:,}"
    return str(v)


def _check_receipts(run: Path) -> tuple[bool, list[str], int, bool, list[str]]:
    audit = [json.loads(l) for l in (run / "audit.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    rc_events = {e.get("label"): e.get("receipt_sha256") for e in audit if e.get("event") == "receipt"}
    chain_index = {e["hash"]: i for i, e in enumerate(audit)}
    receipt_pos = {e.get("label"): i for i, e in enumerate(audit) if e.get("event") == "receipt"}
    rc_ok, rc_msgs, diff_ok, diff_msgs = True, [], True, []
    for r in sorted((run / "cases").glob("*/receipt.json")):
        text = r.read_bytes().decode("utf-8")
        rc = DeletionReceipt.model_validate_json(text)
        if rc_events.get(rc.label) != sha256_text(text):
            rc_ok = False
            rc_msgs.append(f"{rc.label}: receipt hash not in audit log")
        head = rc.hashes.get("audit_head")
        if head not in chain_index or chain_index[head] >= receipt_pos.get(rc.label, -1):
            rc_ok = False
            rc_msgs.append(f"{rc.label}: the audit head the receipt cites is not the entry before its anchor")
        for rep in rc.code_repairs:
            if rep.status == "verified" and not any(
                sha256_bytes(d.read_bytes()) == rep.diff_sha256 for d in r.parent.glob("repair-*.diff")
            ):
                diff_ok = False
                diff_msgs.append(f"{rc.label}: no diff file matches {rep.diff_sha256[:20]}")
    return rc_ok, rc_msgs, len(rc_events), diff_ok, diff_msgs


def verify_bundle(bundle: Path, readme: Path | None = None) -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []
    man_p = bundle / "bundle-manifest.json"
    if not man_p.exists():
        return [("bundle manifest present", False, str(man_p))]
    man = json.loads(man_p.read_text(encoding="utf-8"))

    bad = [
        rel
        for rel, h in man["files"].items()
        if not (bundle / rel).exists() or sha256_bytes((bundle / rel).read_bytes()) != h
    ]
    extra = [
        p.relative_to(bundle).as_posix()
        for p in bundle.rglob("*")
        if p.is_file() and p.name != "bundle-manifest.json" and p.relative_to(bundle).as_posix() not in man["files"]
    ]
    results.append(
        (
            "artifact hashes match the manifest",
            not bad and not extra,
            f"{len(man['files'])} files" if not bad and not extra else f"changed: {bad[:3]} unlisted: {extra[:3]}",
        )
    )

    runs = [d for d in ("demo", "challenge") if (bundle / d / "audit.jsonl").exists()]
    for d in runs:
        ok, msg = verify_chain(bundle / d / "audit.jsonl")
        results.append((f"{d}: audit log hash chain intact", ok, msg))
    if readme and readme.exists():
        # The README is outside the bundle: it pins the manifest hash and the audit head, so a bundle
        # rewritten as a whole (new files, new manifest, truncated log) no longer matches what was published.
        txt = readme.read_text(encoding="utf-8")
        pinned = re.search(r"bundle-manifest sha256: `(sha256:[0-9a-f]{64})`", txt)
        head_pin = re.search(r"audit head: `(sha256:[0-9a-f]{64})`", txt)
        actual = sha256_bytes(man_p.read_bytes())
        last = [
            json.loads(l) for l in (bundle / "demo" / "audit.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()
        ]
        head_ok = bool(head_pin) and bool(last) and last[-1]["hash"] == head_pin.group(1)
        results.append(
            (
                "bundle pinned by the README (manifest hash, audit head)",
                bool(pinned) and pinned.group(1) == actual and head_ok,
                "pinned"
                if pinned and pinned.group(1) == actual and head_ok
                else f"README pins {pinned.group(1)[:20] if pinned else None}..., bundle is {actual[:20]}...",
            )
        )

    for d in runs:
        rc_ok, rc_msgs, n, diff_ok, diff_msgs = _check_receipts(bundle / d)
        results.append((f"{d}: receipts valid and anchored in the audit log", rc_ok, "; ".join(rc_msgs) or f"{n} receipts"))
        results.append((f"{d}: repair diffs match receipt hashes", diff_ok, "; ".join(diff_msgs) or "ok"))

    numbers = score_bundle(bundle)
    published = json.loads((bundle / "numbers.json").read_text(encoding="utf-8"))
    results.append(
        (
            "score.py recomputes numbers.json",
            numbers == published,
            "identical" if numbers == published else "recomputed numbers differ from numbers.json",
        )
    )
    if readme and readme.exists():
        marks = MARK.findall(readme.read_text(encoding="utf-8"))
        wrong = []
        for key, shown in marks:
            try:
                if fmt(lookup(numbers, key), key) != shown.strip():
                    wrong.append(f"{key}: README {shown!r} vs {fmt(lookup(numbers, key), key)!r}")
            except (KeyError, IndexError, ValueError):
                wrong.append(f"{key}: not in numbers.json")
        results.append(
            ("README numbers match score.py", not wrong, f"{len(marks)} markers" if not wrong else "; ".join(wrong[:3]))
        )

    from erasureproof.evaluation.gold import surface_forms
    from erasureproof.proof.receipt import assert_no_raw_pii

    needles = sorted({f for p in PEOPLE.values() for f, _ in surface_forms(p)})
    leaks = []
    for f in bundle.rglob("*"):
        if f.is_file() and f.suffix in (".json", ".jsonl", ".md", ".diff", ".patch", ".txt", ".html"):
            try:
                assert_no_raw_pii(f.read_text(encoding="utf-8", errors="ignore"), needles)
            except ValueError:
                leaks.append(f.relative_to(bundle).as_posix())
    results.append(
        (
            "no raw customer identifiers in published files",
            not leaks,
            "clean" if not leaks else f"found in {sorted(set(leaks))[:4]}",
        )
    )
    return results


def default_bundle() -> Path:
    return ROOT / "verified-run"
