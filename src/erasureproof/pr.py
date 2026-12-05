"""Open the agent's pull request on the operator's fork. Never on upstream.

The PR body is built from receipts (no PII), screened by the output guard, and the whole action
needs an approval bound to (repo, branch, head commit, body hash). Credentials come from the
GitHub CLI's existing login for this one command; no git config is changed.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
from pathlib import Path

from erasureproof.config import Config, sha256_text
from erasureproof.policy.approval import Approver
from erasureproof.policy.guard import screen_output
from erasureproof.proof.audit import AuditLog
from erasureproof.sie.client import Sie


class PrError(RuntimeError):
    pass


def _run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> str:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise PrError(f"{' '.join(cmd[:3])}: {(r.stderr or r.stdout).strip()[:400]}")
    return r.stdout.strip()


def _assert_writable(cfg: Config) -> None:
    from erasureproof.policy.rules import kill_engaged

    if kill_engaged(cfg.path(cfg.policy.kill_file)):
        raise PrError("kill switch engaged: nothing is pushed")


def pr_body(bundle: Path) -> str:
    numbers = json.loads((bundle / "numbers.json").read_text(encoding="utf-8"))
    lines = [
        "## What this fixes",
        "",
        "When a customer deletes their account (`ProfileDeleteView` -> `user.delete()`), Oscar keeps or writes their",
        "personal data in places the deletion never reaches. This branch was produced by an agent that ran a real",
        "deletion against a live sandbox shop, found the surviving copies, traced them to code and fixed them test-first.",
        "",
        "## Commits",
        "",
    ]
    for p in sorted((bundle / "patches").glob("*.patch")):
        subj = next((l[9:] for l in p.read_text(encoding="utf-8").splitlines() if l.startswith("Subject: ")), p.name)
        lines.append(f"- {subj.replace('[PATCH] ', '')}")
    lines += ["", "## Evidence", ""]
    for label, c in numbers["demo"]["cases"].items():
        lines.append(
            f"- `{label}`: outcome **{c['outcome']}**; P0 stores holding the customer after the app's own "
            f"deletion: {c['p0_stores_dirty_after_app_deletion']}, after repair: {c['p0_stores_dirty_after_repair']}; "
            f"regression tests failing before and passing after: {c['regression_tests_fail_before_pass_after']}"
        )
    lines += [
        "",
        "Each regression test was run with the source patch reversed (it must fail, and not on an import or",
        "setup error) and applied (it must pass). Oscar's test modules for the touched apps were run with and",
        "without the patch at the same time; failures present in both runs are not attributed to the patch:",
    ]
    for label, c in numbers["demo"]["cases"].items():
        if c.get("suite_failures_without_patch"):
            lines.append(f"- `{label}`: " + ", ".join(f"`{t}`" for t in c["suite_failures_without_patch"]))
    lines += ["", "Synthetic data only. Opened by ErasureProof on a fork for review; not a request to merge upstream as-is."]
    return "\n".join(lines)


def open_pr(cfg: Config, bundle: Path, approver: Approver, audit: AuditLog, log=print) -> str:
    owner = os.environ.get(cfg.pr.fork_owner_env) or _run(["gh", "api", "user", "--jq", ".login"])
    repo = f"{owner}/{cfg.pr.upstream.split('/', 1)[1]}"
    if cfg.pr.never_target_upstream and repo.lower() == cfg.pr.upstream.lower():
        raise PrError("refusing to open a pull request against upstream")
    branch = "erasureproof/fix-erasure"
    src = cfg.path(cfg.target.source_dir)
    head = json.loads((bundle / "demo" / "manifest.json").read_text(encoding="utf-8"))["target"]["agent_branch_head"]
    if head.startswith(cfg.target.commit):
        raise PrError("the agent branch has no commits to propose")
    body = pr_body(bundle)
    ok, verdict = screen_output(Sie(cfg), body)
    if not ok:
        raise PrError(f"output guard blocked the PR body: {verdict}")
    title = "Erase customer data that survives account deletion"
    payload = json.dumps({"repo": repo, "branch": branch, "head": head, "body": sha256_text(body)}, sort_keys=True)
    a = approver.request("open_pr", repo, payload, f"push {branch} ({head[:10]}) to {repo} and open a PR\n\n{body[:1500]}")
    audit.append(
        actor="orchestrator",
        tool="open_pr",
        decision="allowed" if a.granted else "denied",
        rule=None if a.granted else "approval",
        approval={"payload_sha256": a.payload_sha256, "approver": a.approver, "binding": a.binding},
    )
    if not a.granted:
        raise PrError("open_pr was not approved")
    _assert_writable(cfg)
    if subprocess.run(["gh", "repo", "view", repo], capture_output=True).returncode != 0:
        log(f"pr: creating fork {repo}")
        _run(["gh", "repo", "fork", cfg.pr.upstream, "--clone=false", "--default-branch-only"])
    token = _run(["gh", "auth", "token"])
    basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    log(f"pr: pushing {branch} to {repo}")
    # The credential goes through this one process's environment: not argv, not git config.
    env = {
        **os.environ,
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
        "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {basic}",
    }
    r = subprocess.run(
        ["git", "push", f"https://github.com/{repo}.git", f"{head}:refs/heads/{branch}"],
        cwd=src,
        capture_output=True,
        text=True,
        env=env,
    )
    if r.returncode != 0:
        raise PrError("git push failed: " + (r.stderr or r.stdout).replace(token, "***").replace(basic, "***")[:400])
    base = _run(["gh", "repo", "view", repo, "--json", "defaultBranchRef", "--jq", ".defaultBranchRef.name"])
    body_file = cfg.path(".tmp/pr-body.md")
    body_file.write_text(body, encoding="utf-8")
    existing = _run(["gh", "pr", "list", "--repo", repo, "--head", branch, "--json", "url", "--jq", ".[0].url"], check=False)
    if existing:
        url = existing
        _run(["gh", "pr", "edit", url, "--body-file", str(body_file)], check=False)
    else:
        url = _run(
            [
                "gh",
                "pr",
                "create",
                "--repo",
                repo,
                "--base",
                base,
                "--head",
                branch,
                "--title",
                title,
                "--body-file",
                str(body_file),
            ]
        )
    audit.append(actor="orchestrator", event="pr_opened", repo=repo, branch=branch, head=head, url=url)
    return url
