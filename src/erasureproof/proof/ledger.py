"""Per-call ledger: every SIE and LLM call with model, primitive, latency, tokens and credits.

Inputs and outputs are recorded as hashes only, so the ledger can be published.
"""

from __future__ import annotations

import json
import threading
import time
from contextvars import ContextVar
from pathlib import Path


class Ledger:
    def __init__(self, path: Path | None) -> None:
        self.path = path
        self.entries: list[dict] = []
        self._lock = threading.Lock()
        self.stage = "setup"
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, **entry) -> dict:
        entry = {"seq": len(self.entries) + 1, "ts": round(time.time(), 3), "stage": self.stage, **entry}
        with self._lock:
            self.entries.append(entry)
            if self.path:
                with open(self.path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry

    def totals(self) -> dict:
        out: dict = {"calls": 0, "cached": 0, "credits": 0, "llm_prompt_tokens": 0, "llm_completion_tokens": 0}
        by_primitive: dict[str, int] = {}
        for e in self.entries:
            out["calls"] += 1
            out["cached"] += 1 if e.get("cached") else 0
            out["credits"] += int(e.get("credits") or 0)
            out["llm_prompt_tokens"] += int(e.get("prompt_tokens") or 0)
            out["llm_completion_tokens"] += int(e.get("completion_tokens") or 0)
            key = f"{e.get('provider')}:{e.get('primitive')}"
            by_primitive[key] = by_primitive.get(key, 0) + 1
        out["by_primitive"] = by_primitive
        return out


_NULL = Ledger(None)
_current: ContextVar[Ledger | None] = ContextVar("ledger", default=None)


def current_ledger() -> Ledger:
    return _current.get() or _NULL


def use_ledger(ledger: Ledger) -> None:
    _current.set(ledger)
