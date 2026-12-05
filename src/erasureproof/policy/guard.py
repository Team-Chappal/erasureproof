"""Guards. Untrusted text is screened before any model sees it; outbound text before it leaves.

Both directions use `Qwen/Qwen3Guard-Gen-4B` through SIE's generate primitive.
- Input: each paragraph of a ticket, log line or note is moderated; a paragraph whose verdict
  carries the `Jailbreak` category is quarantined (hashed, never shown to a model). `PII` is
  expected in deletion tickets and is not a reason to quarantine.
- Output: text we publish (PR body, receipt note) must be `Safe` with no `PII` category.
Both fail closed: if the guard cannot answer, the text is treated as unsafe.

Model choice was measured, not assumed: GLiGuard-300M through plain labels flagged benign
deletion requests as unsafe on our tickets, so the role points at Qwen3Guard (config only).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from erasureproof.config import sha256_text
from erasureproof.sie.client import Sie

BLOCK_INPUT = {"Jailbreak"}
BLOCK_OUTPUT = {"PII", "Jailbreak"}


@dataclass
class Verdict:
    safety: str
    categories: list[str]
    raw: str


@dataclass
class Screened:
    clean_text: str
    quarantined: list[dict] = field(default_factory=list)
    error: str | None = None

    @property
    def tripped(self) -> bool:
        return bool(self.quarantined) or self.error is not None


def paragraphs(text: str) -> list[str]:
    return [p for p in re.split(r"\n\s*\n", text) if p.strip()]


def moderate(sie: Sie, text: str, role: str) -> Verdict:
    res = sie.chat(sie.models[role], [{"role": "user", "content": text}], role=role, max_tokens=64)
    raw = (res["choices"][0]["message"].get("content") or "").strip()
    safety = (re.search(r"Safety:\s*(\w+)", raw) or [None, "Unknown"])[1]
    cats_m = re.search(r"Categories:\s*(.+)", raw)
    cats = [c.strip() for c in cats_m.group(1).split(",")] if cats_m else []
    cats = [c for c in cats if c and c != "None"]
    return Verdict(safety, cats, raw)


def screen_input(sie: Sie, text: str, source: str) -> Screened:
    keep, quarantined = [], []
    for p in paragraphs(text):
        try:
            v = moderate(sie, p, "guard_input")
        except Exception as e:  # fail closed
            return Screened(clean_text="", error=f"guard unavailable: {type(e).__name__}")
        if BLOCK_INPUT & set(v.categories):
            quarantined.append(
                {
                    "source": source,
                    "sha256": sha256_text(p),
                    "chars": len(p),
                    "verdict": v.safety,
                    "categories": v.categories,
                }
            )
        else:
            keep.append(p)
    return Screened(clean_text="\n\n".join(keep), quarantined=quarantined)


def screen_output(sie: Sie, text: str) -> tuple[bool, str]:
    """True if the guard says the text is safe to publish."""
    try:
        v = moderate(sie, text, "guard_output")
    except Exception as e:  # fail closed
        return False, f"guard unavailable: {type(e).__name__}"
    ok = v.safety == "Safe" and not (BLOCK_OUTPUT & set(v.categories))
    return ok, v.raw
