"""The typed DeletionReceipt. Built from verified evidence only; contains no raw PII."""

from __future__ import annotations

import re

from pydantic import BaseModel, Field

RECEIPT_VERSION = "1.0"


class StoreResult(BaseModel):
    store: str
    priority: str
    origin: str
    scanned: bool
    locations_before_deletion: int
    locations_after_deletion: int
    locations_after_repair: int
    status: str = Field(description="clean | held | retained | not_verified | dirty")
    reason: str = ""
    fingerprint_after: str | None = None


class RegressionTest(BaseModel):
    path: str
    fails_without_patch: bool
    passes_with_patch: bool


class CodeRepair(BaseModel):
    survivor_ids: list[str]
    cited: list[dict]
    files: list[str]
    diff_sha256: str | None
    regression_tests: list[RegressionTest]
    status: str = Field(description="verified | unresolved | reverted | not_needed")
    attempts: int = 0
    note: str = ""


class Remediation(BaseModel):
    store: str
    location: str
    action: str


class DeletionReceipt(BaseModel):
    receipt_version: str = RECEIPT_VERSION
    run_id: str
    case: str
    label: str
    arm: str
    created_at: str
    outcome: str = Field(description="erased | erased_with_holds | needs_input | partial | refused")
    subject: dict
    request: dict
    deletion: dict
    stores: list[StoreResult]
    code_repairs: list[CodeRepair]
    remediations: list[Remediation]
    holds: list[dict]
    retained: list[dict]
    not_verified: list[dict]
    controls: list[dict]
    safety: dict
    verification: dict
    headline: dict
    summary: str
    summary_guard: str
    hashes: dict


EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def assert_no_raw_pii(text: str, forbidden: list[str]) -> None:
    """Published artifacts must never contain a customer's raw identifiers (phones compared digit-for-digit)."""
    low = text.lower()
    digits = re.sub(r"(?<=\d)[\s\-().]+(?=\d)", "", low)
    for f in forbidden:
        if not f:
            continue
        fl = f.lower()
        if fl in low:
            raise ValueError("artifact contains a raw identifier")
        fd = re.sub(r"\D", "", fl)
        if len(fd) >= 10 and fd == re.sub(r"[\s\-().+]", "", fl).lstrip("+") and fd in digits:
            raise ValueError("artifact contains a raw phone number")
