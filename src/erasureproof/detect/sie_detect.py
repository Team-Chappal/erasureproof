"""The with-SIE detector: the same baseline, plus SIE specialists for what rules cannot see.

- `superlinked/pii-redact` (extract) finds people, emails, phones and addresses in free text;
- `BAAI/bge-m3` (encode) decides whether an extracted name or address is *this* subject;
Everything the baseline finds is kept, so the arms differ only by what SIE adds.
"""

from __future__ import annotations

import math
import re

from erasureproof.detect.baseline import baseline_detect, row_key
from erasureproof.detect.hits import Hit, dedupe, make_hit
from erasureproof.detect.identity import Identity, deobfuscate_email, norm_phone, norm_text
from erasureproof.sie.client import Sie
from erasureproof.stores.base import Record

OBF_TAIL = re.compile(r"\s*(?:@|\(?\[?\bat\b\]?\)?)\s*[\w-]+(?:\s*(?:\.|\(?\[?\bdot\b\]?\)?)\s*[\w-]+)+", re.I)


def is_free_text(r: Record) -> bool:
    t = r.text.strip()
    return len(t) >= 15 and len(t.split()) >= 3 and len(t) <= 6000


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class SieDetector:
    def __init__(self, sie: Sie) -> None:
        self.sie = sie
        th = sie.cfg.sie.thresholds
        self.min_score = th["entity_min_score"]
        self.name_sim = th["name_similarity"]
        self.addr_sim = th["address_similarity"]
        self.labels = sie.cfg.sie.pii_labels

    def __call__(self, records: list[Record], ident: Identity) -> list[Hit]:
        hits = baseline_detect(records, ident)
        free = [r for r in records if is_free_text(r)]
        if not free:
            return hits
        entities = self.sie.extract([r.text for r in free], self.labels)
        pending: list[tuple[Record, dict]] = []
        for rec, ents in zip(free, entities, strict=True):
            for e in ents:
                if e.get("score", 0) < self.min_score:
                    continue
                h = self._direct(rec, e, ident)
                if h:
                    hits.append(h)
                elif e["label"] in ("person", "street address", "city", "postcode"):
                    pending.append((rec, e))
        hits.extend(self._semantic(pending, ident, hits))
        return dedupe(hits)

    # Matches that need no similarity model once SIE has found the span.
    def _direct(self, rec: Record, e: dict, ident: Identity) -> Hit | None:
        text, s, end, label, score = rec.text, e["start"], e["end"], e["label"], e["score"]
        span = text[s:end]
        mk = lambda kind, conf, s_=s, e_=end: make_hit(  # noqa: E731
            rec.store, rec.location, rec.field, kind, s_, e_, text, conf, "sie:extract"
        )
        de = deobfuscate_email(span)
        local_parts = {em.split("@")[0] for em in ident.emails}
        if label in ("email", "person") or " dot " in span.lower():
            if de in ident.emails:
                return mk("email", 0.97 * score)
            if de in local_parts:
                tail = OBF_TAIL.match(text, end)
                full_end = tail.end() if tail else end
                if deobfuscate_email(text[s:full_end]) in ident.emails or tail is None:
                    return mk("email", 0.95 * score, s, full_end)
        if label == "phone number" and norm_phone(span) in ident.phones:
            return mk("phone", 0.97 * score)
        if label == "person":
            n = norm_text(span)
            if n in {norm_text(x) for x in ident.full_names}:
                return mk("name", 0.92 * score)
        if label in ("street address", "postcode"):
            n = norm_text(span)
            if any(norm_text(line) in n or n in norm_text(line) for line in ident.lines if len(n) >= 6):
                return mk("address", 0.9 * score)
        return None

    # Names and addresses written differently ("Ms Murphy", "A. Murphy", "12 Rosewood Ln").
    def _semantic(self, pending: list[tuple[Record, dict]], ident: Identity, known: list[Hit]) -> list[Hit]:
        if not pending:
            return []
        anchored_rows = {row_key(h.location) for h in known} | {h.location for h in known}
        names, addrs = ident.full_names, ident.addresses
        surnames = {n.lower() for n in ident.last_names}
        refs = names + addrs
        if not refs:
            return []
        ref_vecs = self.sie.embed(refs)
        name_vecs, addr_vecs = ref_vecs[: len(names)], ref_vecs[len(names) :]
        spans = [rec.text[e["start"] : e["end"]] for rec, e in pending]
        vecs = self.sie.embed(spans)
        out = []
        for (rec, e), span, v in zip(pending, spans, vecs, strict=True):
            tokens = set(norm_text(span).split())
            anchored = rec.location in anchored_rows or row_key(rec.location) in anchored_rows
            if e["label"] == "person":
                best = max((cosine(v, nv) for nv in name_vecs), default=0)
                # A surname alone is not identifying; it must be the subject's surname AND
                # semantically close to their full name, or sit in a record already tied to them.
                if (tokens & surnames and best >= self.name_sim) or (anchored and best >= self.name_sim - 0.1):
                    out.append(
                        make_hit(
                            rec.store,
                            rec.location,
                            rec.field,
                            "name",
                            e["start"],
                            e["end"],
                            rec.text,
                            0.85 * best,
                            "sie:embed",
                        )
                    )
            else:
                best = max((cosine(v, av) for av in addr_vecs), default=0)
                if best >= self.addr_sim and (anchored or e["label"] == "street address"):
                    out.append(
                        make_hit(
                            rec.store,
                            rec.location,
                            rec.field,
                            "address",
                            e["start"],
                            e["end"],
                            rec.text,
                            0.85 * best,
                            "sie:embed",
                        )
                    )
        return out
