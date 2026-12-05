"""The target repository and the live shop process.

The agent never edits the pinned clone. It works in a git worktree on its own branch,
and the live shop and Oscar's tests both import code from that worktree.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import requests

from erasureproof.config import Config

PY = sys.executable


def git(args: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=check)


def ensure_source(cfg: Config) -> Path:
    """Clone the target at the pinned commit if it is not present."""
    src = cfg.path(cfg.target.source_dir)
    if not (src / ".git").exists():
        src.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", cfg.target.repo_url, str(src)], check=True)
    head = git(["rev-parse", "--short", "HEAD"], src).stdout.strip()
    if not head.startswith(cfg.target.commit) and not cfg.target.commit.startswith(head):
        git(["checkout", cfg.target.commit], src)
    return src


def reset_worktree(cfg: Config, branch: str) -> Path:
    """Create a fresh worktree of the pinned commit on `branch`."""
    src = ensure_source(cfg)
    wt = cfg.worktree
    if wt.exists():
        git(["worktree", "remove", "--force", str(wt)], src, check=False)
        if wt.exists():
            import shutil

            shutil.rmtree(wt, ignore_errors=True)
    git(["worktree", "prune"], src, check=False)
    git(["branch", "-D", branch], src, check=False)
    git(["worktree", "add", "-b", branch, str(wt), cfg.target.commit], src)
    return wt


def local_tmp_env(cfg: Config) -> dict[str, str]:
    """Keep temp files inside the workspace (SQLite writes temp files during migrations)."""
    tmp = cfg.path(".tmp")
    tmp.mkdir(exist_ok=True)
    return {"TEMP": str(tmp), "TMP": str(tmp), "SQLITE_TMPDIR": str(tmp)}


def django_env(cfg: Config) -> dict[str, str]:
    wt = cfg.worktree
    env = dict(os.environ)
    env.update(local_tmp_env(cfg))
    env["PYTHONPATH"] = os.pathsep.join([str(wt / "src"), str(wt / "sandbox")])
    env["DJANGO_SETTINGS_MODULE"] = "erasureproof.world.oscar_settings"
    env["EP_STORES_DIR"] = str(cfg.stores_path)
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_django_script(cfg: Config, module: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([PY, "-m", module, *args], env=django_env(cfg), capture_output=True, text=True, cwd=cfg.worktree)


class Shop:
    """The live Oscar process, served by Django's development server."""

    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.proc: subprocess.Popen | None = None
        self.log_path = cfg.path("sandbox/server.out")

    @property
    def url(self) -> str:
        return self.cfg.app.base_url

    def start(self, timeout: float = 90) -> None:
        self.stop_stale()
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.log_path, "ab") as out:  # the child process keeps its own handle
            self.proc = subprocess.Popen(
                [PY, "-m", "django", "runserver", f"{self.cfg.app.host}:{self.cfg.app.port}", "--noreload"],
                env=django_env(self.cfg),
                cwd=self.cfg.worktree,
                stdout=out,
                stderr=subprocess.STDOUT,
            )
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"shop exited early; see {self.log_path}")
            try:
                if requests.get(self.url + "/", timeout=3).status_code < 500:
                    return
            except requests.RequestException:
                pass
            time.sleep(0.5)
        raise RuntimeError(f"shop did not become ready; see {self.log_path}")

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None

    def restart(self) -> None:
        self.stop()
        self.start()

    def stop_stale(self) -> None:
        """A shop left over from an interrupted run would serve stale code; refuse to share the port."""
        try:
            requests.get(self.url + "/", timeout=1)
        except requests.RequestException:
            return
        raise RuntimeError(f"port {self.cfg.app.port} already serves something; stop it first")

    def __enter__(self) -> Shop:
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()
