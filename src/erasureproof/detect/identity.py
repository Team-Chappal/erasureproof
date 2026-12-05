"""Who we are looking for: the identifiers of one data subject, normalised for matching."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from erasureproof.config import pii_hash


def norm_email(s: str) -> str:
    return s.strip().lower()


def norm_phone(s: str) -> str:
    """Digits only, UK national form: +44 161 496 0123 -> 01614960123."""
    d = re.sub(r"\D", "", s)
    if d.startswith("44") and len(d) >= 12:
        d = "0" + d[2:]
    return d


def norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w@.+ ]", " ", s.lower())).strip()


def norm_postcode(s: str) -> str:
    return re.sub(r"\s", "", s.upper())


def deobfuscate_email(s: str) -> str:
    """'alice dot murphy at example dot test' -> 'alice.murphy@example.test'."""
    t = s.lower()
    t = re.sub(r"\s*[\[(]?\s*\bdot\b\s*[\])]?\s*", ".", t)
    t = re.sub(r"\s*[\[(]?\s*\bat\b\s*[\])]?\s*", "@", t)
    return re.sub(r"\s+", "", t)


@dataclass
class Identity:
    subject: str
    emails: list[str] = field(default_factory=list)
    phones: list[str] = field(default_factory=list)
    first_names: list[str] = field(default_factory=list)
    last_names: list[str] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)  # street lines
    cities: list[str] = field(default_factory=list)
    postcodes: list[str] = field(default_factory=list)
    user_ids: list[int] = field(default_factory=list)
    order_numbers: list[str] = field(default_factory=list)
    # True when another customer has the same full name: a name alone then proves nothing.
    shared_name: bool = False
    # Database rows ('table:rowid') that belong to this subject's own orders.
    linked_rows: list[str] = field(default_factory=list)

    @property
    def full_names(self) -> list[str]:
        return [f"{f} {l}" for f in self.first_names for l in self.last_names]

    @property
    def addresses(self) -> list[str]:
        out = []
        for i, line in enumerate(self.lines):
            city = self.cities[i] if i < len(self.cities) else ""
            pc = self.postcodes[i] if i < len(self.postcodes) else ""
            out.append(", ".join(x for x in (line, city, pc) if x))
        return out

    def normalized(self) -> Identity:
        addrs = list(
            dict.fromkeys(
                (
                    l.strip(),
                    (self.cities[i] if i < len(self.cities) else "").strip(),
                    (self.postcodes[i] if i < len(self.postcodes) else "").strip(),
                )
                for i, l in enumerate(self.lines)
                if l
            )
        )
        return Identity(
            subject=self.subject,
            emails=sorted({norm_email(e) for e in self.emails if e}),
            phones=sorted({norm_phone(p) for p in self.phones if p}),
            first_names=sorted({f.strip() for f in self.first_names if f}),
            last_names=sorted({l.strip() for l in self.last_names if l}),
            lines=[a[0] for a in addrs],
            cities=[a[1] for a in addrs],
            postcodes=[a[2] for a in addrs],
            user_ids=sorted(set(self.user_ids)),
            order_numbers=sorted(set(self.order_numbers)),
            shared_name=self.shared_name,
            linked_rows=sorted(set(self.linked_rows)),
        )

    def public(self) -> dict:
        """A PII-free summary for logs and receipts."""
        return {
            "subject": self.subject,
            "email_hmac": [pii_hash(e) for e in self.emails],
            "identifier_counts": {
                "emails": len(self.emails),
                "phones": len(self.phones),
                "names": len(self.full_names),
                "addresses": len(self.lines),
            },
            "user_ids": self.user_ids,
            "order_numbers": self.order_numbers,
        }
