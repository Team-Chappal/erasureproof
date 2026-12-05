"""Shared state for one run: config, SIE, stores, code index, policy, audit, evidence."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from erasureproof.codeindex import CodeIndex
from erasureproof.config import Config
from erasureproof.detect.hits import Hit, StoreScan
from erasureproof.detect.identity import Identity
from erasureproof.detect.scan import get_detector, scan_store
from erasureproof.policy.approval import Approver
from erasureproof.policy.holds import Hold
from erasureproof.proof.audit import AuditLog
from erasureproof.proof.ledger import Ledger
from erasureproof.sie.client import Sie
from erasureproof.stores.base import Record, StoreAdapter
from erasureproof.stores.registry import discover_stores

PLACEHOLDER = {"email": "[EMAIL]", "phone": "[PHONE]", "name": "[NAME]", "address": "[ADDRESS]", "postcode": "[POSTCODE]"}


def redact(text: str, hits: list[Hit], replacement: str | None = None) -> str:
    """Replace every detected span with a typed placeholder (or `replacement`). Models only see this view."""
    spans = sorted({(h.start, h.end, h.pii_type) for h in hits}, key=lambda s: (s[0], -s[1]))
    out, pos = [], 0
    for s, e, kind in spans:
        if s < pos:
            pos = max(pos, e)
            continue
        out.append(text[pos:s])
        out.append(replacement or PLACEHOLDER.get(kind, "[PII]"))
        pos = e
    out.append(text[pos:])
    return "".join(out)


@dataclass
class Survivor:
    sid: str
    store: str
    location: str
    field: str
    pii_types: list[str]
    redacted: str
    held_by: str | None = None

    def view(self) -> dict:
        return {
            "survivor_id": self.sid,
            "store": self.store,
            "location": self.location,
            "field": self.field,
            "pii_types": self.pii_types,
            "redacted_text": self.redacted[:400],
            **({"held_by": self.held_by} if self.held_by else {}),
        }


@dataclass
class Workspace:
    cfg: Config
    sie: Sie
    arm: str
    run_dir: Path
    audit: AuditLog
    ledger: Ledger
    approver: Approver
    case: str = ""
    identity: Identity | None = None
    holds: list[Hold] = field(default_factory=list)
    held_rows: dict[str, Hold] = field(default_factory=dict)
    survivors: dict[str, Survivor] = field(default_factory=dict)
    citations: list[dict] = field(default_factory=list)
    changes: list[dict] = field(default_factory=list)  # applied patches and tests
    remediations: list[dict] = field(default_factory=list)
    _stores: dict[str, StoreAdapter] | None = None
    _index: CodeIndex | None = None
    _index_baseline: CodeIndex | None = None

    # ---------------------------------------------------------------- stores
    def stores(self, refresh: bool = False) -> dict[str, StoreAdapter]:
        if self._stores is None or refresh:
            self._stores = discover_stores(self.cfg)
        return self._stores

    def detector(self):
        return get_detector(self.arm, self.sie)

    def scan(self, name: str, ident: Identity | None = None) -> tuple[StoreScan, dict[str, Record]]:
        store = self.stores()[name]
        ident = ident or self.identity
        result = scan_store(store, ident, self.detector())
        records = {r.location: r for r in store.records()} if result.scanned else {}
        return result, records

    def is_held(self, location: str) -> Hold | None:
        parts = location.split(":")
        return self.held_rows.get(":".join(parts[:2])) if len(parts) >= 2 else None

    # ---------------------------------------------------------------- code
    def index(self) -> CodeIndex:
        if self.arm == "sie":
            if self._index is None:
                self._index = CodeIndex(self.cfg.worktree, self.cfg.target.code_glob, self.sie)
            return self._index
        if self._index_baseline is None:
            self._index_baseline = CodeIndex(self.cfg.worktree, self.cfg.target.code_glob, None)
        return self._index_baseline
