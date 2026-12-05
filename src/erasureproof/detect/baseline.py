"""The without-SIE detector: the strongest cheap scan a competent engineer writes in an afternoon.

1. case-insensitive exact match of every known identifier (email, full name, street line, postcode)
2. regular expressions for emails and phone numbers, compared after normalisation
3. a column-name allowlist: first_name + last_name in the same row, phone/email/postcode columns
No NER, no embeddings, no reranker.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable

from erasureproof.detect.hits import Hit, dedupe, make_hit
from erasureproof.detect.identity import Identity, norm_email, norm_phone, norm_postcode
from erasureproof.stores.base import Record

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?:\+?44|0)[\d\s()-]{9,14}\d")
FIRST_COLS = {"first_name", "firstname", "given_name"}
LAST_COLS = {"last_name", "lastname", "surname", "family_name"}
PHONE_COLS = {"phone", "phone_number", "telephone", "mobile"}
EMAIL_COLS = {"email", "e_mail", "guest_email", "email_address", "customer email address", "to"}
POSTCODE_COLS = {"postcode", "zip", "postal_code"}


def _find_all(text: str, needle: str) -> Iterable[tuple[int, int]]:
    if not needle:
        return
    low, n = text.lower(), needle.lower()
    i = low.find(n)
    while i != -1:
        yield i, i + len(n)
        i = low.find(n, i + 1)


def row_key(location: str) -> str:
    return location.rsplit(":", 1)[0]


def detect_record(rec: Record, ident: Identity) -> list[Hit]:
    hits: list[Hit] = []
    t = rec.text
    add = lambda kind, s, e, conf, det: hits.append(  # noqa: E731
        make_hit(rec.store, rec.location, rec.field, kind, s, e, t, conf, det)
    )
    for e in ident.emails:
        for s, end in _find_all(t, e):
            add("email", s, end, 1.0, "exact")
    for n in ident.full_names:
        for s, end in _find_all(t, n):
            add("name", s, end, 0.9, "exact")
    for line in ident.lines:
        for s, end in _find_all(t, line):
            add("address", s, end, 0.95, "exact")
    for pc in ident.postcodes:
        for s, end in _find_all(t, pc):
            add("postcode", s, end, 0.8, "exact")
    for m in EMAIL_RE.finditer(t):
        if norm_email(m.group()) in ident.emails:
            add("email", m.start(), m.end(), 1.0, "regex")
    for m in PHONE_RE.finditer(t):
        if norm_phone(m.group()) in ident.phones:
            add("phone", m.start(), m.end(), 0.97, "regex")
    f = rec.field.lower()
    if f in PHONE_COLS and norm_phone(t) in ident.phones:
        add("phone", 0, len(t), 0.97, "column")
    if f in EMAIL_COLS and norm_email(t) in ident.emails:
        add("email", 0, len(t), 1.0, "column")
    if f in POSTCODE_COLS and norm_postcode(t) in {norm_postcode(p) for p in ident.postcodes}:
        add("postcode", 0, len(t), 0.8, "column")
    return hits


def detect_rows(records: list[Record], ident: Identity) -> list[Hit]:
    """Row-level rule: a first_name and a last_name column in the same row that match the subject."""
    rows: dict[str, dict[str, Record]] = defaultdict(dict)
    for r in records:
        if r.field.lower() in FIRST_COLS | LAST_COLS:
            rows[row_key(r.location)][r.field.lower()] = r
    hits = []
    firsts = {n.lower() for n in ident.first_names}
    lasts = {n.lower() for n in ident.last_names}
    for cols in rows.values():
        fr = next((cols[c] for c in FIRST_COLS if c in cols), None)
        lr = next((cols[c] for c in LAST_COLS if c in cols), None)
        if fr and lr and fr.text.strip().lower() in firsts and lr.text.strip().lower() in lasts:
            for r in (fr, lr):
                hits.append(make_hit(r.store, r.location, r.field, "name", 0, len(r.text), r.text, 0.95, "column"))
    return hits


def baseline_detect(records: list[Record], ident: Identity) -> list[Hit]:
    hits: list[Hit] = []
    for r in records:
        hits.extend(detect_record(r, ident))
    hits.extend(detect_rows(records, ident))
    return dedupe(hits)
