"""Run manifest: what ran, against what, with which models, and the hash of every artifact."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime

from erasureproof.config import sha256_bytes
from erasureproof.proof.audit import verify_chain


def write_run_manifest(run) -> dict:
    cfg = run.cfg
    artifacts = {}
    for p in sorted(run.run_dir.rglob("*")):
        if p.is_file() and "private" not in p.parts and p.name != "manifest.json":
            artifacts[p.relative_to(run.run_dir).as_posix()] = sha256_bytes(p.read_bytes())
    ok, chain = verify_chain(run.run_dir / "audit.jsonl")
    src = cfg.path(cfg.target.source_dir)
    manifest = {
        "run_id": run.run_dir.name,
        "created_at": datetime.now(UTC).isoformat(),
        "arm": run.ws.arm,
        "target": {"repo": cfg.target.repo_url, "base_commit": cfg.target.commit,
                   "agent_branch_head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=cfg.worktree,
                                                       capture_output=True, text=True).stdout.strip(),
                   "python_lines": count_python_lines(src)},
        "models": cfg.sie.models,
        "llm_providers": [p.model_dump() for p in cfg.llm.providers],
        "llm_dead_providers": sorted(run.llm.dead),
        "config_sha256": cfg.hash(),
        "cases": {k: {"outcome": r.outcome, "headline": r.headline} for k, r in run.receipts.items()},
        "ledger_totals": run.ledger.totals(),
        "audit_chain": chain if ok else f"BROKEN: {chain}",
        "artifacts": artifacts,
    }
    (run.run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def count_python_lines(root) -> int:
    n = 0
    for p in root.rglob("*.py"):
        if ".git" in p.parts:
            continue
        try:
            n += sum(1 for _ in p.open(encoding="utf-8", errors="ignore"))
        except OSError:
            continue
    return n
