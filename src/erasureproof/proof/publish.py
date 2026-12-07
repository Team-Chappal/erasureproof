"""Assemble verified-run/: the PII-free evidence bundle a judge can check offline."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from erasureproof.config import Config, sha256_bytes
from erasureproof.proof.score import score_bundle
from erasureproof.proof.verify import HEAD_PIN, MARK, PIN, fmt, lookup

ABLATION_FILES = ("gold.jsonl", "compare.json")
ARM_FILES = ("residual.jsonl",)
ARM_GLOBS = ("hits-*.jsonl", "investigator-transcript-*.json", "investigator-ledger-*.jsonl")


RUN_DIRS = ("demo", "challenge")


def _copy_run(src: Path, dst: Path) -> None:
    for p in src.rglob("*"):
        if p.is_file() and "private" not in p.relative_to(src).parts:
            out = dst / p.relative_to(src)
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, out)


def publish(
    cfg: Config,
    demo_dir: Path,
    ablation_dir: Path | None,
    bundle: Path,
    readme: Path | None,
    challenge_dir: Path | None = None,
) -> dict:
    if bundle.exists():
        shutil.rmtree(bundle)
    (bundle / "demo").mkdir(parents=True)
    _copy_run(demo_dir, bundle / "demo")
    if challenge_dir:
        _copy_run(challenge_dir, bundle / "challenge")
    if ablation_dir:
        (bundle / "ablation").mkdir()
        for f in ABLATION_FILES:
            shutil.copyfile(ablation_dir / f, bundle / "ablation" / f)
        for arm in ("baseline", "sie"):
            (bundle / "ablation" / arm).mkdir()
            for f in list(ARM_FILES) + [p.name for g in ARM_GLOBS for p in (ablation_dir / arm).glob(g)]:
                if (ablation_dir / arm / f).exists():
                    shutil.copyfile(ablation_dir / arm / f, bundle / "ablation" / arm / f)
    shutil.copyfile(cfg.path("eval/gold_writers.json"), bundle / "gold_writers.json")
    pdir = bundle / "patches"
    pdir.mkdir()
    head = json.loads((demo_dir / "manifest.json").read_text(encoding="utf-8"))["target"]["agent_branch_head"]
    subprocess.run(
        ["git", "format-patch", "-q", f"{cfg.target.commit}..{head}", "-o", str(pdir)],
        cwd=cfg.path(cfg.target.source_dir),
        check=True,
    )
    numbers = score_bundle(bundle)
    (bundle / "numbers.json").write_bytes(json.dumps(numbers, indent=2, sort_keys=True).encode("utf-8"))
    write_manifest(bundle)
    if readme and readme.exists():
        update_readme(readme, numbers)
        pin_bundle(readme, bundle)
    return numbers


def write_manifest(bundle: Path) -> None:
    files = {
        p.relative_to(bundle).as_posix(): sha256_bytes(p.read_bytes())
        for p in sorted(bundle.rglob("*"))
        if p.is_file() and p.name != "bundle-manifest.json"
    }
    (bundle / "bundle-manifest.json").write_bytes(json.dumps({"files": files}, indent=2).encode("utf-8"))


def rescore(bundle: Path, readme: Path | None) -> dict:
    """Re-derive numbers.json from the evidence already in the bundle, after score.py learns a new number.

    Only numbers.json and the manifest change. Receipts, logs, ledgers and patches are read, never written,
    so the audit head stays the same and every earlier check still applies.
    """
    numbers = score_bundle(bundle)
    (bundle / "numbers.json").write_bytes(json.dumps(numbers, indent=2, sort_keys=True).encode("utf-8"))
    write_manifest(bundle)
    if readme and readme.exists():
        update_readme(readme, numbers)
        pin_bundle(readme, bundle)
    return numbers


def pin_bundle(readme: Path, bundle: Path) -> None:
    """Write the manifest hash and the audit head into the README, outside the bundle they pin."""
    man = sha256_bytes((bundle / "bundle-manifest.json").read_bytes())
    lines = [l for l in (bundle / "demo" / "audit.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    head = json.loads(lines[-1])["hash"]
    text = readme.read_text(encoding="utf-8")
    text = PIN.sub(lambda m: f"{m.group(1)}{man}{m.group(3)}", text)
    text = HEAD_PIN.sub(lambda m: f"{m.group(1)}{head}{m.group(3)}", text)
    readme.write_text(text, encoding="utf-8")


def update_readme(readme: Path, numbers: dict) -> None:
    """Numbers in the README are written by this function from numbers.json, never by hand."""
    text = readme.read_text(encoding="utf-8")

    def sub(m: re.Match) -> str:
        try:
            return f"<!--ep:{m.group(1)}-->{fmt(lookup(numbers, m.group(1)), m.group(1))}<!--/ep-->"
        except (KeyError, IndexError, ValueError):
            return m.group(0)

    readme.write_text(MARK.sub(sub, text), encoding="utf-8")
