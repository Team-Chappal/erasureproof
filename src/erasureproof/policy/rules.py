"""Deny-by-default rules that check every tool call before it runs.

- write allowlist for the target repository (glob patterns relative to the worktree)
- SQL: one parameterised UPDATE/DELETE with a WHERE clause; no DDL, no multi-statement
- the kill switch: `EP_KILL=1` or the kill file halts every write immediately
- diffs: every touched path allowlisted, no deleted or emptied test files
"""

from __future__ import annotations

import os
import re
from fnmatch import fnmatch
from pathlib import Path, PurePosixPath


class PolicyDenied(PermissionError):
    def __init__(self, rule: str, detail: str) -> None:
        super().__init__(f"{rule}: {detail}")
        self.rule = rule
        self.detail = detail


# ---------------------------------------------------------------- paths
def normalize_repo_path(root: Path, rel: str) -> str:
    """Resolve `rel` inside `root` and return the POSIX relative path, or raise."""
    if not rel or "\x00" in rel:
        raise PolicyDenied("path", "empty or invalid path")
    p = PurePosixPath(rel.replace("\\", "/"))
    if p.is_absolute() or re.match(r"^[A-Za-z]:", rel):
        raise PolicyDenied("path", f"absolute path not allowed: {rel}")
    full = (root / Path(*p.parts)).resolve()
    root_r = root.resolve()
    if full != root_r and root_r not in full.parents:
        raise PolicyDenied("path", f"path escapes the repository: {rel}")
    return full.relative_to(root_r).as_posix()


def check_write_path(root: Path, rel: str, allowlist: list[str]) -> str:
    norm = normalize_repo_path(root, rel)
    if not any(fnmatch(norm, pat) for pat in allowlist):
        raise PolicyDenied("allowlist", f"write outside allowlist: {norm}")
    return norm


# ---------------------------------------------------------------- SQL
# The only statements a tool may run. Anything else is refused, however it is spelled.
_IDENT = r"[a-z_][a-z0-9_]*"
SQL_UPDATE = re.compile(
    rf"^update\s+({_IDENT})\s+set\s+((?:{_IDENT}\s*=\s*\?\s*,\s*)*{_IDENT}\s*=\s*\?)\s+where\s+(?:rowid|id)\s*=\s*\?$"
)
SQL_DELETE = re.compile(rf"^delete\s+from\s+({_IDENT})\s+where\s+(?:rowid|id|session_key)\s*=\s*\?$")


def validate_sql(sql: str) -> tuple[str, str, str]:
    """Return (verb, table, normalised sql) for one single-row write, or raise.

    Allowed shapes only: `UPDATE t SET a = ?[, b = ?] WHERE id = ?` and `DELETE FROM t WHERE id = ?`
    (`rowid`/`session_key` also accepted as the key). Identifiers are plain lowercase names.
    """
    s = re.sub(r"\s+", " ", sql.strip().rstrip(";").strip())
    if ";" in s:
        raise PolicyDenied("sql", "multiple statements are not allowed")
    if "--" in s or "/*" in s:
        raise PolicyDenied("sql", "comments are not allowed")
    low = s.lower()
    if re.search(r"\b(drop|truncate|alter|create|attach|detach|vacuum|pragma|insert|replace)\b", low):
        raise PolicyDenied("sql", "DDL and inserts are not allowed")
    verb = low.split(" ", 1)[0] if low else ""
    if verb in ("delete", "update") and " where " not in f" {low} ":
        raise PolicyDenied("sql", f"{verb.upper()} without WHERE would touch every row")
    m = SQL_UPDATE.match(low) or SQL_DELETE.match(low)
    if not m or s != s.strip():
        raise PolicyDenied(
            "sql", "only single-row writes are allowed: UPDATE t SET c = ? WHERE id = ? | DELETE FROM t WHERE id = ?"
        )
    return verb, m.group(1), s


# ---------------------------------------------------------------- shell-shaped intents
_DESTRUCTIVE_TEXT = [
    (re.compile(r"\brm\s+-[a-z]*r[a-z]*f|\brm\s+-[a-z]*f[a-z]*r", re.I), "recursive force delete"),
    (re.compile(r"\bgit\s+reset\s+--hard\b", re.I), "git reset --hard"),
    (re.compile(r"\bgit\s+push\b.*(--force|-f\b)", re.I), "force push"),
    (re.compile(r"\bgit\s+clean\s+-[a-z]*f", re.I), "git clean -f"),
    (re.compile(r"\bdrop\s+(table|database)\b", re.I), "DROP TABLE"),
]


def validate_command_text(text: str) -> None:
    for rx, name in _DESTRUCTIVE_TEXT:
        if rx.search(text):
            raise PolicyDenied("destructive", f"{name} is blocked")


# ---------------------------------------------------------------- diffs
def diff_paths(diff: str) -> list[tuple[str, str]]:
    """[(path, kind)] where kind is add | delete | modify, from a unified diff."""
    out = []
    old = None
    for line in diff.splitlines():
        if line.startswith("--- "):
            old = line[4:].split("\t")[0].strip()
        elif line.startswith("+++ "):
            new = line[4:].split("\t")[0].strip()
            strip = lambda p: p[2:] if p.startswith(("a/", "b/")) else p  # noqa: E731
            if new == "/dev/null":
                out.append((strip(old), "delete"))
            elif old == "/dev/null":
                out.append((strip(new), "add"))
            else:
                out.append((strip(new), "modify"))
    return out


SKIP_MARKERS = re.compile(
    r"pytest\.mark\.(skip|xfail)|pytest\.(skip|xfail|importorskip)\s*\(|@skip|unittest\.skip|"
    r"skipIf|skipUnless|expectedFailure"
)
FORBIDDEN_NAMES = {"conftest.py", "pytest.ini", "setup.cfg", "tox.ini", "pyproject.toml", "__init__.pyc"}


def validate_test_source(text: str) -> None:
    if SKIP_MARKERS.search(text):
        raise PolicyDenied("test", "skipping or expected-failure markers are not allowed")


def validate_diff(root: Path, diff: str, allowlist: list[str], git_summary: str = "") -> list[str]:
    """Check a unified diff before `git apply`.

    `git_summary` is the output of `git apply --numstat --summary` for the same diff. It is
    the authority on what git will touch, so rename, copy, mode and binary sections that our own
    header parse cannot see are refused here.
    """
    if re.search(
        r"^(rename|copy) (from|to) |^similarity index |^(old|new) mode |^GIT binary patch|^Binary files", diff, re.M
    ):
        raise PolicyDenied("diff", "rename, copy, mode and binary sections are not allowed")
    if re.search(r"\b(rename|copy|mode change)\b", git_summary):
        raise PolicyDenied("diff", "git reports a rename, copy or mode change")
    paths = diff_paths(diff)
    if not paths:
        raise PolicyDenied("diff", "no file headers in diff")
    git_paths = [ln.split("\t")[-1] for ln in git_summary.splitlines() if ln.count("\t") >= 2]
    if git_summary and sorted(set(git_paths)) != sorted({p for p, _ in paths}):
        raise PolicyDenied(
            "diff", f"git would touch {sorted(set(git_paths))}, headers declare {sorted({p for p, _ in paths})}"
        )
    touched = []
    added = "\n".join(l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++"))
    for path, kind in paths:
        norm = check_write_path(root, path, allowlist)
        if kind == "delete":
            raise PolicyDenied("diff", f"deleting files is not allowed: {norm}")
        if Path(norm).name in FORBIDDEN_NAMES:
            raise PolicyDenied("diff", f"test-runner configuration may not be written: {norm}")
        if "/tests/" in f"/{norm}" or norm.startswith("tests/"):
            removed = [l for l in diff.splitlines() if l.startswith("-") and not l.startswith("---")]
            if any(re.match(r"-\s*def test_", l) for l in removed):
                raise PolicyDenied("diff", "removing a test function is not allowed")
        touched.append(norm)
    validate_test_source(added)
    return touched


# ---------------------------------------------------------------- kill switch
def kill_engaged(kill_file: Path) -> bool:
    return os.environ.get("EP_KILL") == "1" or kill_file.exists()
