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
    except Exception as e:  # a store that cannot be read is not_verified, never clean
        result.reason = f"read failed: {type(e).__name__}: {e}"
        return result
    result.scanned = True
    result.records_scanned = len(records)
    result.hits = dedupe(detector(records, ident))
    return result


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
