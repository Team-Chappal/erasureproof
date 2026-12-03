#!/usr/bin/env python3
"""Mine real repair cases from a repository's own history.

A case is only emitted when the repository's own tests prove both halves:

    base commit + test change   -> the test FAILS   (the bug is real and reproducible)
    base commit + fix change    -> the test PASSES  (the fix is the thing under test)

This is the same construction SWE-bench uses, applied to any repo with `fix`
commits that touch both source and tests. Nothing is synthesised: the base
commit, the test and the patch all come from the project's real history.

Usage:
    python tools/mine_cases.py --repo .repos/sqlglot --limit 4 --out cases/cases.jsonl
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Case:
    id: str
    commit: str
    base_commit: str
    subject: str
    test_files: list[str]
    src_files: list[str]
    base_command: str
    head_command: str
    base_exit: int
    head_exit: int
    base_tail: str
    head_tail: str
    mined_at: str = field(default_factory=lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))


def git(repo: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def pytest(repo: Path, targets: list[str], extra: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *targets, *extra],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, tail(output, 5)


def tail(text: str, lines: int) -> str:
    kept = [line.rstrip() for line in text.strip().splitlines() if line.strip()]
    return "\n".join(kept[-lines:])


def changed_files(repo: Path, commit: str) -> list[str]:
    code, out = git(repo, "show", "--name-only", "--pretty=format:", commit)
    return [line.strip() for line in out.splitlines() if line.strip()]


def find_candidates(repo: Path, scan: int, subject_pattern: str) -> list[tuple[str, str]]:
    code, out = git(repo, "log", f"-n{scan}", "--format=%H%x09%s")
    candidates = []
    for line in out.splitlines():
        if "\t" not in line:
            continue
        sha, subject = line.split("\t", 1)
        if re.match(subject_pattern, subject, re.IGNORECASE):
            candidates.append((sha, subject))
    return candidates


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--limit", type=int, default=10, help="stop after this many verified cases")
    parser.add_argument("--scan", type=int, default=3000, help="how many commits to scan")
    parser.add_argument("--tests-prefix", default="tests/")
    parser.add_argument("--src-prefix", default="sqlglot/")
    parser.add_argument("--subject-pattern", default=r"^fix(\(|:|!)")
    parser.add_argument("--pytest-args", nargs="*", default=["-q", "-p", "no:cacheprovider"])
    parser.add_argument("--max-candidates", type=int, default=40)
    args = parser.parse_args()

    repo = args.repo.resolve()
    if not (repo / ".git").exists():
        print(f"not a git repository: {repo}", file=sys.stderr)
        return 2

    _, original = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    original = original.strip() or "main"

    candidates = find_candidates(repo, args.scan, args.subject_pattern)
    print(f"scanning {len(candidates)} fix commits for verified cases (limit {args.limit})")

    cases: list[Case] = []
    examined = 0
    try:
        for sha, subject in candidates:
            if len(cases) >= args.limit or examined >= args.max_candidates:
                break
            files = changed_files(repo, sha)
            test_files = [f for f in files if f.startswith(args.tests_prefix) and f.endswith(".py")]
            src_files = [f for f in files if f.startswith(args.src_prefix) and f.endswith(".py")]
            if not test_files or not src_files:
                continue
            examined += 1
            target_tests = test_files[:2]
            git(repo, "checkout", "-q", "-f", f"{sha}^")
            # Apply only the test change onto the base commit: the test now exists and should fail.
            for test_file in target_tests:
                git(repo, "checkout", "-q", sha, "--", test_file)
            base_exit, base_tail = pytest(repo, target_tests, args.pytest_args)
            if base_exit == 0:
                git(repo, "checkout", "-q", "-f", original)
                print(f"  skip {sha[:8]} {subject[:60]}: test passes on base")
                continue
            # Now apply the real fix and replay the same tests.
            for src_file in src_files:
                git(repo, "checkout", "-q", sha, "--", src_file)
            head_exit, head_tail = pytest(repo, target_tests, args.pytest_args)
            git(repo, "checkout", "-q", "-f", original)

            if head_exit == 0:
                case = Case(
                    id=sha[:8],
                    commit=sha,
                    base_commit=f"{sha}^",
                    subject=subject,
                    test_files=target_tests,
                    src_files=src_files,
                    base_command="python -m pytest " + " ".join(target_tests),
                    head_command="python -m pytest " + " ".join(target_tests),
                    base_exit=base_exit,
                    head_exit=head_exit,
                    base_tail=base_tail,
                    head_tail=head_tail,
                )
                cases.append(case)
                print(f"  CASE {case.id} {subject[:60]}")
            else:
                print(f"  skip {sha[:8]} {subject[:60]}: still fails after fix")
    finally:
        git(repo, "checkout", "-q", "-f", original)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as handle:
        for case in cases:
            handle.write(json.dumps(asdict(case), ensure_ascii=False) + "\n")

    print(f"\nverified {len(cases)} case(s) from {examined} candidate(s) -> {args.out}")
    return 0 if cases else 1


if __name__ == "__main__":
    raise SystemExit(main())
