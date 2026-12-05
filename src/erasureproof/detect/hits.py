"""Detection results."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from erasureproof.config import sha256_text


@dataclass(frozen=True)
class Hit:
    store: str
    location: str
    field: str
    pii_type: str  # email | phone | name | address | postcode
    start: int
    end: int
    value_sha256: str
    confidence: float
    detector: str  # exact | column | regex | sie:extract | sie:embed

    def to_dict(self) -> dict:
        return asdict(self)


def make_hit(store, location, fld, pii_type, start, end, text, confidence, detector) -> Hit:
    return Hit(
        store=store,
        location=location,
        field=fld,
        pii_type=pii_type,
        start=start,
        end=end,
        value_sha256=sha256_text(text[start:end].lower()),
        confidence=round(float(confidence), 4),
        detector=detector,
    )


@dataclass
class StoreScan:
    store: str
    priority: str
    origin: str
    scanned: bool
    reason: str = ""
    records_scanned: int = 0
    hits: list[Hit] = field(default_factory=list)

    @property
    def locations(self) -> list[str]:
        return sorted({h.location for h in self.hits})

    @property
    def dirty(self) -> bool:
        return bool(self.hits)

    def summary(self) -> dict:
        return {
            "store": self.store,
            "priority": self.priority,
            "origin": self.origin,
            "scanned": self.scanned,
            "reason": self.reason,
            "records_scanned": self.records_scanned,
            "hit_count": len(self.hits),
            "locations": self.locations,
            "pii_types": sorted({h.pii_type for h in self.hits}),
        }


def dedupe(hits: list[Hit]) -> list[Hit]:
    """Keep the highest-confidence hit per (location, overlapping span, type)."""
    best: dict[tuple, Hit] = {}
    for h in sorted(hits, key=lambda h: -h.confidence):
        key = (h.location, h.pii_type)
        clash = next(
            (k for k, v in best.items() if k[:2] == key and v.start < h.end and h.start < v.end), None
        )
        if clash is None:
            best[(*key, h.start, h.end)] = h
    return sorted(best.values(), key=lambda h: (h.store, h.location, h.start))
