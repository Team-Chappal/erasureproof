"""The gold set: every occurrence of a subject's personal data in every store, labelled by an oracle.

The oracle is not a detector. It knows exactly which strings the world generator wrote for each
synthetic person (world/people.py and world/surprise.py), including every spelling it used, and it
finds them by exact case-insensitive search. Detectors never see these spelling lists.
The gold file is written once per fixture, hashed, and the hash goes into the ablation manifest.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from erasureproof.config import canonical_json, sha256_text
from erasureproof.stores.base import StoreAdapter
from erasureproof.world.people import PEOPLE, Person

FIRST_COLS = {"first_name"}
LAST_COLS = {"last_name"}


def phone_forms(p: Person) -> list[str]:
    digits = "".join(ch for ch in p.phone if ch.isdigit())
    nat = digits
    intl = "44" + digits[1:]
    spaced = p.phone
    return list(dict.fromkeys([spaced, nat, "+" + intl, spaced.replace(" ", "-"), "+44 " + spaced[1:]]))


def surface_forms(p: Person) -> list[tuple[str, str]]:
    """(text, pii_type) the world generator is known to have written for this person."""
    forms = [(p.email, "email"), (p.full_name, "name"), (p.line1, "address"), (p.postcode, "postcode")]
    forms += [(f, "phone") for f in phone_forms(p)]
    extra = {
        "alice": [
            ("alice dot murphy at example dot test", "email"),
            ("Ms Murphy", "name"),
            ("A. Murphy", "name"),
            ("Rosewood Ln", "address"),
        ],
        "dave": [("D. Okafor", "name")],
    }
    forms += extra.get(p.key, [])
    return forms


@dataclass(frozen=True)
class GoldOccurrence:
    subject: str
    store: str
    location: str
    pii_type: str
    start: int
    end: int

    def key(self) -> tuple:
        return (self.subject, self.store, self.location, self.start, self.end)


def oracle(stores: dict[str, StoreAdapter], subject: str, orders: dict[str, str] | None = None) -> list[GoldOccurrence]:
    """`orders` maps person key -> order number (from sandbox/world.json): privileged world knowledge."""
    from erasureproof.detect.scan import group_key
    from erasureproof.policy.holds import order_row_keys

    p = PEOPLE[subject]
    shared = any(o.key != p.key and o.full_name == p.full_name for o in PEOPLE.values())
    forms = surface_forms(p)
    out: list[GoldOccurrence] = []
    for name, store in stores.items():
        if not store.health().ok:
            continue
        recs = list(store.records())
        found: list[GoldOccurrence] = []
        rows: dict[str, dict] = {}
        for r in recs:
            low = r.text.lower()
            taken: list[tuple[int, int]] = []
            for text, kind in sorted(forms, key=lambda f: -len(f[0])):
                t = text.lower()
                i = low.find(t)
                while i != -1:
                    if not any(s < i + len(t) and i < e for s, e in taken):
                        taken.append((i, i + len(t)))
                        found.append(GoldOccurrence(subject, name, r.location, kind, i, i + len(t)))
                    i = low.find(t, i + 1)
            if r.field in FIRST_COLS | LAST_COLS:
                rows.setdefault(r.location.rsplit(":", 1)[0], {})[r.field] = r
        for cols in rows.values():
            f, l = cols.get("first_name"), cols.get("last_name")
            if f and l and f.text.strip() == p.first_name and l.text.strip() == p.last_name:
                for r in (f, l):
                    found.append(GoldOccurrence(subject, name, r.location, "name", 0, len(r.text)))
        if shared:
            # A shared name belongs to this person only where something of theirs alone sits beside it.
            order_no = (orders or {}).get(subject)
            anchored = {group_key(store.kind, g.location) for g in found if g.pii_type != "name"}
            anchored |= {group_key(store.kind, r.location) for r in recs if order_no and order_no in r.text}
            if order_no and name == "db":
                linked = set(order_row_keys(store.path, [order_no]))
                anchored |= {group_key(store.kind, r.location) for r in recs if group_key(store.kind, r.location) in linked}
            found = [g for g in found if g.pii_type != "name" or group_key(store.kind, g.location) in anchored]
        out += found
    return sorted(set(out), key=lambda g: g.key())


def write_gold(path: Path, occurrences: list[GoldOccurrence]) -> str:
    lines = [canonical_json(asdict(o)) for o in occurrences]
    body = "\n".join(lines) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body.encode("utf-8"))
    return sha256_text(body)


def read_gold(path: Path) -> list[GoldOccurrence]:
    return [GoldOccurrence(**json.loads(l)) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
