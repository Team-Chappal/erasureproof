"""Run a detector arm over every store and report per-store results."""

from __future__ import annotations

from collections.abc import Callable

from erasureproof.detect.baseline import baseline_detect
from erasureproof.detect.hits import Hit, StoreScan, dedupe
from erasureproof.detect.identity import Identity
from erasureproof.stores.base import Record, StoreAdapter

Detector = Callable[[list[Record], Identity], list[Hit]]


def scan_store(store: StoreAdapter, ident: Identity, detector: Detector) -> StoreScan:
    h = store.health()
    result = StoreScan(store=store.name, priority=store.priority, origin=store.origin, scanned=False)
    if not h.ok:
        result.reason = h.reason
        return result
    try:
        records = list(store.records())
        hits = dedupe(detector(records, ident))
    except Exception as e:  # a store that cannot be read is not_verified, never clean
        result.reason = f"read failed: {type(e).__name__}: {e}"
        return result
    result.scanned = True
    result.records_scanned = len(records)
    result.hits = attribute(hits, records, ident, store.kind) if ident.shared_name else hits
    return result


def group_key(kind: str, location: str) -> str:
    """The unit a record belongs to: a database row, a CSV row, one email, one log line, one JSON object."""
    if kind == "text_lines":
        return location
    if kind == "mail_dir":
        return location.split(":", 1)[0]
    if kind == "generic_file" and location.startswith("$"):
        return location.rsplit(".", 1)[0]
    return location.rsplit(":", 1)[0]


def attribute(hits: list[Hit], records: list[Record], ident: Identity, kind: str) -> list[Hit]:
    """When another customer has the same name, a name hit counts only if the same row, email, line or
    object also carries something that is this subject's alone: an email, phone, street line or postcode
    hit, one of their order numbers, or a database row that belongs to one of their orders."""
    anchored: set[str] = set()
    for h in hits:
        if h.pii_type != "name":
            anchored.add(group_key(kind, h.location))
    for r in records:
        if any(n in r.text for n in ident.order_numbers):
            anchored.add(group_key(kind, r.location))
    linked = set(ident.linked_rows)
    for r in records:
        g = group_key(kind, r.location)
        if g.rsplit("!", 1)[-1] in linked:
            anchored.add(g)
    return [h for h in hits if h.pii_type != "name" or group_key(kind, h.location) in anchored]


def scan_all(stores: dict[str, StoreAdapter], ident: Identity, detector: Detector) -> dict[str, StoreScan]:
    return {name: scan_store(s, ident, detector) for name, s in stores.items()}


def get_detector(arm: str, sie=None) -> Detector:
    if arm == "baseline":
        return baseline_detect
    if arm == "sie":
        from erasureproof.detect.sie_detect import SieDetector

        return SieDetector(sie)
    raise ValueError(f"unknown arm {arm}")


def merge_hits(*groups: list[Hit]) -> list[Hit]:
    return dedupe([h for g in groups for h in g])
