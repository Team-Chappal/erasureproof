"""Assemble verified-run/: the PII-free evidence bundle a judge can check offline."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from erasureproof.config import Config, sha256_bytes
from erasureproof.proof.score import score_bundle
from erasureproof.proof.verify import MARK, fmt, lookup

ABLATION_FILES = ("gold.jsonl", "compare.json")
ARM_FILES = ("residual.jsonl", "investigator-transcript.json", "investigator-ledger.jsonl")


def publish(cfg: Config, demo_dir: Path, ablation_dir: Path | None, bundle: Path, readme: Path | None) -> dict:
    if bundle.exists():
        shutil.rmtree(bundle)
    (bundle / "demo").mkdir(parents=True)
    for p in demo_dir.rglob("*"):
        if p.is_file() and "private" not in p.relative_to(demo_dir).parts:
            dst = bundle / "demo" / p.relative_to(demo_dir)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst)
    if ablation_dir:
        (bundle / "ablation").mkdir()
        for f in ABLATION_FILES:
            shutil.copyfile(ablation_dir / f, bundle / "ablation" / f)
        for arm in ("baseline", "sie"):
            (bundle / "ablation" / arm).mkdir()
            for f in list(ARM_FILES) + [p.name for p in (ablation_dir / arm).glob("hits-*.jsonl")]:
                if (ablation_dir / arm / f).exists():
                    shutil.copyfile(ablation_dir / arm / f, bundle / "ablation" / arm / f)
    shutil.copyfile(cfg.path("eval/gold_writers.json"), bundle / "gold_writers.json")
    pdir = bundle / "patches"
    pdir.mkdir()
    subprocess.run(["git", "format-patch", "-q", f"{cfg.target.commit}..HEAD", "-o", str(pdir)],
                   cwd=cfg.worktree, check=True)
    numbers = score_bundle(bundle)
    (bundle / "numbers.json").write_bytes(json.dumps(numbers, indent=2, sort_keys=True).encode("utf-8"))
    files = {p.relative_to(bundle).as_posix(): sha256_bytes(p.read_bytes())
             for p in sorted(bundle.rglob("*")) if p.is_file()}
    (bundle / "bundle-manifest.json").write_bytes(json.dumps({"files": files}, indent=2).encode("utf-8"))
    if readme and readme.exists():
        update_readme(readme, numbers)
    return numbers


def update_readme(readme: Path, numbers: dict) -> None:
    """Numbers in the README are written by this function from numbers.json, never by hand."""
    text = readme.read_text(encoding="utf-8")

    def sub(m: re.Match) -> str:
        try:
            return f"<!--ep:{m.group(1)}-->{fmt(lookup(numbers, m.group(1)))}<!--/ep-->"
        except (KeyError, IndexError, ValueError):
            return m.group(0)

    readme.write_text(MARK.sub(sub, text), encoding="utf-8")
