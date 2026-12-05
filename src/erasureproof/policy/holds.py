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


def held_row_keys(db: Path, holds: list[Hold]) -> dict[str, Hold]:
    """Map 'table:rowid' -> Hold for every row that belongs to a held order."""
    if not holds or not db.exists():
        return {}
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    out: dict[str, Hold] = {}
    try:
        for h in holds:
            row = con.execute(
                "select id, shipping_address_id, billing_address_id from order_order where number = ?",
                (h.order_number,),
            ).fetchone()
            if not row:
                continue
            oid, sid, bid = row
            out[f"order_order:{oid}"] = h
            if sid:
                out[f"order_shippingaddress:{sid}"] = h
            if bid:
                out[f"order_billingaddress:{bid}"] = h
            for table, col in ORDER_TABLES.items():
                if col and table != "order_order":
                    try:
                        for (rid,) in con.execute(f"select rowid from {table} where {col} = ?", (oid,)):
                            out[f"{table}:{rid}"] = h
                    except sqlite3.Error:
                        continue
    finally:
        con.close()
    return out
