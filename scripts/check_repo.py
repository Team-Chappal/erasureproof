#!/usr/bin/env python3
"""Repository invariants for Floorplan.

These are the repo-level promises that a reader (or a judge) is entitled to
check without running the product: the README opens with the four required
sections, the licence and republish permission are present, and no secret
material is tracked.

Run locally:  python scripts/check_repo.py
CI:           .github/workflows/repo-invariants.yml
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_README_SECTIONS = ["Workflow", "Input", "Action", "Proof"]
PERMISSION_LINE = "Superlinked has permission to republish this project as an example."


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def check_readme(errors: list[str]) -> None:
    text = read(ROOT / "README.md")
    if not text:
        fail(errors, "README.md is missing or empty")
        return

    positions = []
    for section in REQUIRED_README_SECTIONS:
        match = re.search(rf"^##\s+{re.escape(section)}\s*$", text, re.MULTILINE)
        if match is None:
            fail(errors, f"README.md is missing the '## {section}' section")
        else:
            positions.append((match.start(), section))

    if len(positions) == len(REQUIRED_README_SECTIONS):
        order = [name for _, name in sorted(positions)]
        if order != REQUIRED_README_SECTIONS:
            fail(
                errors,
                "README.md sections are out of order: expected "
                + " → ".join(REQUIRED_README_SECTIONS)
                + ", found "
                + " → ".join(order),
            )


def check_licence(errors: list[str]) -> None:
    licence = read(ROOT / "LICENSE")
    if "Apache License" not in licence:
        fail(errors, "LICENSE must contain the Apache License text")
    if PERMISSION_LINE not in read(ROOT / "NOTICE"):
        fail(errors, "NOTICE must contain the Superlinked republish permission line")


def check_env_example(errors: list[str]) -> None:
    env_example = read(ROOT / ".env.example")
    if not env_example:
        fail(errors, ".env.example is missing")
    elif "SIE_API_KEY=" not in env_example:
        fail(errors, ".env.example must declare SIE_API_KEY")


def check_no_tracked_secrets(errors: list[str]) -> None:
    forbidden = [".env", "secrets.json", "credentials.json"]
    for name in forbidden:
        if (ROOT / name).exists():
            fail(errors, f"refusing to ship a tracked secret file: {name}")


def check_docs_present(errors: list[str]) -> None:
    required = [
        "docs/problem-statement.md",
        "docs/scoring-criteria.csv",
        "research/COUNCIL-FINAL.md",
    ]
    for relative in required:
        if not (ROOT / relative).exists():
            fail(errors, f"missing required document: {relative}")


def main() -> int:
    errors: list[str] = []
    check_readme(errors)
    check_licence(errors)
    check_env_example(errors)
    check_no_tracked_secrets(errors)
    check_docs_present(errors)

    if errors:
        print(f"{len(errors)} invariant failure(s):", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    print("all repository invariants hold")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
