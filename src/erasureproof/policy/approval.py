"""Human approval, bound to the exact payload.

An approval covers sha256(action | target | payload). If the payload changes after approval
(a different diff, a different SQL statement), the approval no longer matches and the call is refused.
Modes:
  interactive  ask on the terminal, show the payload, require "yes"
  auto         approve and record that the operator pre-approved with --yes (for CI / recordings)
  deny         refuse every write (dry run)
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

from erasureproof.config import sha256_text


@dataclass(frozen=True)
class Approval:
    action: str
    target: str
    payload_sha256: str
    approver: str
    granted: bool

    @property
    def binding(self) -> str:
        return approval_binding(self.action, self.target, self.payload_sha256)


def approval_binding(action: str, target: str, payload_sha256: str) -> str:
    return sha256_text(f"{action}|{target}|{payload_sha256}")


class Approver:
    def __init__(self, mode: str = "interactive", out=print) -> None:
        if mode not in ("interactive", "auto", "deny"):
            raise ValueError(mode)
        self.mode = mode
        self.out = out

    def request(self, action: str, target: str, payload: str, summary: str) -> Approval:
        sha = sha256_text(payload)
        if self.mode == "deny":
            return Approval(action, target, sha, "policy: approval mode deny", False)
        if self.mode == "auto":
            return Approval(action, target, sha, "operator pre-approval (--yes)", True)
        self.out(f"\n[approval needed] {action} -> {target}\n{summary}\npayload {sha}")
        if not sys.stdin or not sys.stdin.isatty():
            return Approval(action, target, sha, "no terminal: refused", False)
        ans = input("Type 'yes' to approve: ").strip().lower()
        return Approval(action, target, sha, "operator (interactive)", ans == "yes")
