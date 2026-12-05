"""Append-only, hash-chained audit log of every tool call and decision.

Each entry carries the hash of the previous one, so editing, deleting or reordering any line
breaks the chain and `verify_chain` names the first bad entry.
"""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

from erasureproof.config import canonical_json, sha256_text

GENESIS = "sha256:" + "0" * 64


def entry_hash(entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "hash"}
    return sha256_text(canonical_json(body))


class AuditLog:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.entries: list[dict] = []
        if path.exists():
            self.entries = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]

    @property
    def head(self) -> str:
        return self.entries[-1]["hash"] if self.entries else GENESIS

    def append(self, **fields) -> dict:
        with self._lock:
            entry = {"seq": len(self.entries) + 1, "ts": round(time.time(), 3), "prev": self.head, **fields}
            entry["hash"] = entry_hash(entry)
            self.entries.append(entry)
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(canonical_json(entry) + "\n")
            return entry


def verify_chain(path: Path) -> tuple[bool, str]:
    if not path.exists():
        return False, "audit log missing"
    prev = GENESIS
    n = 0
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            return False, f"entry {i}: blank line (entry removed)"
        e = json.loads(line)
        if e.get("seq") != i:
            return False, f"entry {i}: sequence number {e.get('seq')} (entries removed or reordered)"
        if e.get("prev") != prev:
            return False, f"entry {i}: previous-hash mismatch"
        if entry_hash(e) != e.get("hash"):
            return False, f"entry {i}: content was edited"
        prev = e["hash"]
        n = i
    return True, f"{n} entries, chain intact"
