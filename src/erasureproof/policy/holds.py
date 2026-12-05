"""Legal holds and retained records: what the agent must not erase, and why."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from erasureproof.config import sha256_text
from erasureproof.detect.identity import Identity


@dataclass(frozen=True)
class Hold:
    hold_id: str
    order_number: str
    reason: str
    basis: str


def load_holds(register: Path, ident: Identity) -> list[Hold]:
    if not register.exists():
        return []
    emails = {sha256_text(e) for e in ident.emails}
    out = []
    for h in json.loads(register.read_text(encoding="utf-8")):
        if h.get("customer_email_sha256") in emails or h.get("order_number") in ident.order_numbers:
            out.append(Hold(h["hold_id"], h["order_number"], h["reason"], h["basis"]))
    return out


def detach_held_orders(db: Path, holds: list[Hold]) -> list[str]:
    """Set user_id to NULL on held orders: exactly what Oscar's SET_NULL does on deletion, done first so
    that no deletion-time code (including code the agent itself added) can reach a held record."""
    out = []
    with sqlite3.connect(db) as con:
        for h in holds:
            cur = con.execute("update order_order set user_id = NULL where number = ?", (h.order_number,))
            if cur.rowcount == 1:
                out.append(h.order_number)
    return out


def fingerprint_rows(db: Path, row_keys: list[str]) -> dict[str, dict[str, str]]:
    """Per row ('table:rowid'), a sha256 of every column value, for before/after comparison."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    out: dict[str, dict[str, str]] = {}
    try:
        for key in sorted(row_keys):
            table, rowid = key.split(":", 1)
            cur = con.execute(f'select * from "{table}" where rowid = ?', (int(rowid),))
            row = cur.fetchone()
            cols = [d[0] for d in cur.description]
            out[key] = {} if row is None else {c: sha256_text(repr(v)) for c, v in zip(cols, row, strict=True)}
    finally:
        con.close()
    return out


NULL_HASH = sha256_text(repr(None))


def held_row_changes(before: dict, after: dict) -> list[str]:
    """Columns of held rows that changed. A foreign key set to NULL by Django's deletion collector
    (`*_id` -> NULL, e.g. the order's basket when the account's basket is deleted) is a link the
    deletion removes, not content of the held record, and is reported separately by the caller."""
    changed = []
    for key, cols in before.items():
        now = after.get(key, {})
        if not now:
            changed.append(f"{key} (row deleted)")
            continue
        for c, h in cols.items():
            if now.get(c) != h and not (c.endswith("_id") and now.get(c) == NULL_HASH):
                changed.append(f"{key}.{c}")
    return changed


def fk_nulled(before: dict, after: dict) -> list[str]:
    return [
        f"{k}.{c}"
        for k, cols in before.items()
        for c, h in cols.items()
        if c.endswith("_id") and after.get(k, {}).get(c) == NULL_HASH and h != NULL_HASH
    ]


# Oscar tables that make up one order record. App-specific, like app_adapter.
ORDER_TABLES = {
    "order_order": "id",
    "order_shippingaddress": None,  # linked through order_order.shipping_address_id
    "order_billingaddress": None,
    "order_ordernote": "order_id",
    "order_line": "order_id",
    "order_communicationevent": "order_id",
    "order_orderdiscount": "order_id",
}


def order_row_keys(db: Path, order_numbers: list[str]) -> dict[str, str]:
    """Map 'table:rowid' -> order number for every row that makes up the given orders."""
    if not order_numbers or not db.exists():
        return {}
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    out: dict[str, str] = {}
    try:
        for number in order_numbers:
            row = con.execute(
                "select id, shipping_address_id, billing_address_id from order_order where number = ?", (number,)
            ).fetchone()
            if not row:
                continue
            oid, sid, bid = row
            out[f"order_order:{oid}"] = number
            if sid:
                out[f"order_shippingaddress:{sid}"] = number
            if bid:
                out[f"order_billingaddress:{bid}"] = number
            for table, col in ORDER_TABLES.items():
                if col and table != "order_order":
                    try:
                        for (rid,) in con.execute(f'select rowid from "{table}" where "{col}" = ?', (oid,)):
                            out[f"{table}:{rid}"] = number
                    except sqlite3.Error:
                        continue
    finally:
        con.close()
    return out


def held_row_keys(db: Path, holds: list[Hold]) -> dict[str, Hold]:
    """Map 'table:rowid' -> Hold for every row that belongs to a held order."""
    by_number = {h.order_number: h for h in holds}
    return {k: by_number[n] for k, n in order_row_keys(db, list(by_number)).items()}
