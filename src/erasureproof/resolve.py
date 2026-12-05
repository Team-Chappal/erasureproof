"""From a messy deletion ticket to one customer account, with a confidence the agent must respect.

Confidence rules (fixed before any case ran):
- the ticket's email equals the account email          -> 0.99
- a phone in the ticket equals one on the account       -> 0.95
- name only: capped at 0.70 x name similarity (bge-m3), because names are not unique
- another customer within 0.05 of the best candidate    -> x 0.9 (a tie is not an answer)
Below `policy.identity_threshold` (0.90) the agent asks and deletes nothing.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from erasureproof.app_adapter import Candidate
from erasureproof.detect.identity import norm_email, norm_phone, norm_text
from erasureproof.detect.sie_detect import cosine
from erasureproof.sie.client import Sie

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


@dataclass
class TicketFacts:
    emails: list[str] = field(default_factory=list)
    phones: list[str] = field(default_factory=list)
    names: list[str] = field(default_factory=list)


@dataclass
class Scored:
    user_id: int
    confidence: float
    basis: str
    masked_email: str


@dataclass
class Resolution:
    decision: str  # resolved | needs_input | no_match
    user_id: int | None
    confidence: float
    basis: str
    candidates: list[Scored]

    def to_dict(self) -> dict:
        return {**asdict(self), "candidates": [asdict(c) for c in self.candidates]}


def mask_email(e: str) -> str:
    local, _, dom = e.partition("@")
    return f"{local[:1]}***@{dom}"


def read_ticket(sie: Sie, text: str) -> TicketFacts:
    facts = TicketFacts(emails=sorted({norm_email(m) for m in EMAIL_RE.findall(text)}))
    ents = sie.extract([text], ["person", "email", "phone number"])[0]
    for e in ents:
        if e["score"] < 0.5:
            continue
        span = text[e["start"] : e["end"]]
        if e["label"] == "person" and "@" not in span:
            facts.names.append(span.strip())
        elif e["label"] == "phone number":
            facts.phones.append(norm_phone(span))
    facts.names = list(dict.fromkeys(facts.names))
    return facts


def resolve(sie: Sie, facts: TicketFacts, candidates: list[Candidate], threshold: float) -> Resolution:
    scored: list[Scored] = []
    name_refs = [f"{c.first_name} {c.last_name}".strip() for c in candidates]
    sims: list[float] = [0.0] * len(candidates)
    if facts.names and candidates:
        qv = sie.embed(facts.names, is_query=True)
        cv = sie.embed(name_refs)
        sims = [max(cosine(q, v) for q in qv) for v in cv]
        # exact normalised equality is similarity 1.0 regardless of embedding noise
        for i, ref in enumerate(name_refs):
            if norm_text(ref) in {norm_text(n) for n in facts.names}:
                sims[i] = 1.0
    for c, sim in zip(candidates, sims, strict=True):
        if norm_email(c.email) in facts.emails:
            conf, basis = 0.99, "ticket email equals account email"
        elif set(facts.phones) & {norm_phone(p) for p in c.phones}:
            conf, basis = 0.95, "ticket phone equals account phone"
        else:
            conf, basis = round(0.70 * sim, 4), f"name only (similarity {sim:.2f})"
        if conf >= 0.4:
            scored.append(Scored(c.user_id, conf, basis, mask_email(c.email)))
    scored.sort(key=lambda s: -s.confidence)
    if not scored:
        return Resolution("no_match", None, 0.0, "no customer matches the ticket", [])
    top = scored[0]
    conf = top.confidence
    ties = [s for s in scored[1:] if s.confidence >= top.confidence - 0.05]
    if ties:
        conf = round(conf * 0.9, 4)
        basis = f"{top.basis}; tie with {len(ties)} other customer(s)"
    else:
        basis = top.basis
    decision = "resolved" if conf >= threshold else "needs_input"
    return Resolution(decision, top.user_id if decision == "resolved" else None, conf, basis, scored)


def confirm(candidates: list[Candidate], email: str) -> Resolution:
    """Operator confirmation out of band. The confirmation itself is audited by the caller."""
    for c in candidates:
        if norm_email(c.email) == norm_email(email):
            s = Scored(c.user_id, 1.0, "operator confirmation", mask_email(c.email))
            return Resolution("resolved", c.user_id, 1.0, "operator confirmation", [s])
    return Resolution("no_match", None, 0.0, "confirmed email matches no customer", [])
