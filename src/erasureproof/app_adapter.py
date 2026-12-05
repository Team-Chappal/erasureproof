"""The only app-specific code: how to read a customer's identity out of Oscar, and how to
run Oscar's own deletion path. Everything else (stores, detection, repair, proof) is generic."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from erasureproof.detect.identity import Identity


@dataclass
class Candidate:
    user_id: int
    email: str
    first_name: str
    last_name: str
    phones: list[str]
    order_numbers: list[str]


def _con(db: Path) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def list_customers(db: Path) -> list[Candidate]:
    con = _con(db)
    try:
        out = []
        for u in con.execute("select id, email, first_name, last_name from auth_user where is_staff = 0 order by id"):
            orders = con.execute(
                "select o.number, s.phone_number from order_order o "
                "left join order_shippingaddress s on s.id = o.shipping_address_id where o.user_id = ?",
                (u["id"],),
            ).fetchall()
            out.append(
                Candidate(
                    user_id=u["id"],
                    email=u["email"],
                    first_name=u["first_name"],
                    last_name=u["last_name"],
                    phones=[o["phone_number"] for o in orders if o["phone_number"]],
                    order_numbers=[o["number"] for o in orders],
                )
            )
        return out
    finally:
        con.close()


def trace_identity(db: Path, user_id: int, subject: str) -> Identity:
    """Everything the shop itself links to this account, read before deletion."""
    con = _con(db)
    try:
        u = con.execute("select id, email, first_name, last_name from auth_user where id = ?", (user_id,)).fetchone()
        if u is None:
            raise LookupError(f"user {user_id} not found")
        ident = Identity(
            subject=subject,
            emails=[u["email"]],
            first_names=[u["first_name"]],
            last_names=[u["last_name"]],
            user_ids=[u["id"]],
        )
        rows = con.execute(
            "select o.number, o.guest_email, s.first_name, s.last_name, s.line1, s.line4, s.postcode, s.phone_number "
            "from order_order o left join order_shippingaddress s on s.id = o.shipping_address_id "
            "where o.user_id = ?",
            (user_id,),
        ).fetchall()
        for r in rows:
            ident.order_numbers.append(r["number"])
            if r["guest_email"]:
                ident.emails.append(r["guest_email"])
            if r["first_name"]:
                ident.first_names.append(r["first_name"])
            if r["last_name"]:
                ident.last_names.append(r["last_name"])
            if r["line1"]:
                ident.lines.append(r["line1"])
                ident.cities.append(r["line4"] or "")
                ident.postcodes.append(r["postcode"] or "")
            if r["phone_number"]:
                ident.phones.append(r["phone_number"])
        for a in con.execute(
            "select line1, line4, postcode, phone_number from address_useraddress where user_id = ?", (user_id,)
        ):
            ident.lines.append(a["line1"])
            ident.cities.append(a["line4"] or "")
            ident.postcodes.append(a["postcode"] or "")
            if a["phone_number"]:
                ident.phones.append(a["phone_number"])
        return ident.normalized()
    finally:
        con.close()


def user_exists(db: Path, user_id: int) -> bool:
    con = _con(db)
    try:
        return con.execute("select 1 from auth_user where id = ?", (user_id,)).fetchone() is not None
    finally:
        con.close()


def linked_row_keys(db: Path, order_numbers: list[str]) -> list[str]:
    """Database rows that belong to the subject's own orders: shipping/billing address, notes, lines."""
    from erasureproof.policy.holds import order_row_keys

    return sorted(order_row_keys(db, order_numbers))


def full_identity(db: Path, user_id: int, subject: str) -> Identity:
    """trace_identity plus the two facts attribution needs: is the name shared, which rows are theirs."""
    from erasureproof.detect.identity import norm_text

    ident = trace_identity(db, user_id, subject)
    names = {norm_text(n) for n in ident.full_names}
    ident.shared_name = any(
        c.user_id != user_id and norm_text(f"{c.first_name} {c.last_name}") in names for c in list_customers(db)
    )
    ident.linked_rows = linked_row_keys(db, ident.order_numbers)
    return ident
