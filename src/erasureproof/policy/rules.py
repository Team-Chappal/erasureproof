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
_DDL = re.compile(r"\b(drop|truncate|alter|create|attach|detach|vacuum|pragma|replace\s+into|insert)\b", re.I)


def validate_sql(sql: str) -> str:
    s = sql.strip().rstrip(";").strip()
    if ";" in s:
        raise PolicyDenied("sql", "multiple statements are not allowed")
    if "--" in s or "/*" in s:
        raise PolicyDenied("sql", "comments are not allowed")
    if _DDL.search(s):
        raise PolicyDenied("sql", "DDL and inserts are not allowed")
    verb = s.split(None, 1)[0].lower() if s else ""
    if verb not in ("update", "delete"):
        raise PolicyDenied("sql", f"only UPDATE or DELETE may write; got {verb or 'nothing'}")
    m = re.search(r"\bwhere\b(.*)$", s, re.I | re.S)
    if not m:
        raise PolicyDenied("sql", f"{verb.upper()} without WHERE would touch every row")
    cond = m.group(1).strip()
    if re.fullmatch(r"(1\s*=\s*1|true|1|'[^']*'\s*=\s*'[^']*')", cond, re.I):
        raise PolicyDenied("sql", "WHERE clause matches every row")
    if "?" not in cond:
        raise PolicyDenied("sql", "WHERE values must be bound parameters (?)")
    return s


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


def validate_diff(root: Path, diff: str, allowlist: list[str]) -> list[str]:
    paths = diff_paths(diff)
    if not paths:
        raise PolicyDenied("diff", "no file headers in diff")
    touched = []
    for path, kind in paths:
        norm = check_write_path(root, path, allowlist)
        if kind == "delete":
            raise PolicyDenied("diff", f"deleting files is not allowed: {norm}")
        if "/tests/" in f"/{norm}" or norm.startswith("tests/"):
            removed = [l for l in diff.splitlines() if l.startswith("-") and not l.startswith("---")]
            if any(re.match(r"-\s*def test_", l) for l in removed):
                raise PolicyDenied("diff", "removing a test function is not allowed")
            if any("pytest.mark.skip" in l or "@skip" in l for l in diff.splitlines() if l.startswith("+")):
                raise PolicyDenied("diff", "skipping tests is not allowed")
        touched.append(norm)
    return touched


# ---------------------------------------------------------------- kill switch
def kill_engaged(kill_file: Path) -> bool:
    return os.environ.get("EP_KILL") == "1" or kill_file.exists()
