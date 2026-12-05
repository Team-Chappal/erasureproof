"""The store adapter interface.

An adapter turns one data store into addressable text records and can rewrite or delete a
record by its location. It knows nothing about people: detection lives in `erasureproof.detect`.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field

from erasureproof.config import StoreSpec, canonical_json, sha256_text

ERASED = "[erased]"


@dataclass(frozen=True)
class Record:
    store: str
    location: str  # stable address inside the store, e.g. "order_ordernote:1:message"
    field: str  # column / header / key name, "" for free text
    text: str


@dataclass
class Health:
    ok: bool
    reason: str = ""


class StoreError(RuntimeError):
    pass


class ImmutableStore(StoreError):
    pass


@dataclass
class StoreAdapter:
    name: str
    spec: StoreSpec
    origin: str = "declared"  # declared | discovered
    meta: dict = field(default_factory=dict)

    @property
    def priority(self) -> str:
        return self.spec.priority

    @property
    def kind(self) -> str:
        return self.spec.adapter

    def health(self) -> Health:
        raise NotImplementedError

    def records(self) -> Iterator[Record]:
        raise NotImplementedError

    def rewrite(self, location: str, new_text: str) -> None:
        """Replace the full text at `location`."""
        raise StoreError(f"{self.name} does not support rewrite")

    def delete(self, location: str) -> None:
        """Remove the whole record (row, file, message) at `location`."""
        raise StoreError(f"{self.name} does not support delete")

    def fingerprint(self) -> str:
        items = sorted((r.location, sha256_text(r.text)) for r in self.records())
        return sha256_text(canonical_json(items))

    def describe(self) -> dict:
        h = self.health()
        return {
            "name": self.name,
            "adapter": self.kind,
            "priority": self.priority,
            "origin": self.origin,
            "reachable": h.ok,
            "reason": h.reason,
            "immutable": self.spec.immutable,
            **self.meta,
        }
