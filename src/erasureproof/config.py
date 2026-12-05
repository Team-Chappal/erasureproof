"""Configuration: config.yaml plus .env, validated and hashed."""

from __future__ import annotations

import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]


class StoreSpec(BaseModel):
    adapter: str
    path: str | None = None
    priority: str = "P0"
    immutable: bool = False
    retention_days: int | None = None
    bucket: str | None = None
    credentials_env: str | None = None


class TargetSpec(BaseModel):
    name: str
    repo_url: str
    commit: str
    source_dir: str
    worktree_dir: str
    code_glob: str
    test_modules: list[str]
    regression_test_dir: str


class AppSpec(BaseModel):
    host: str
    port: int
    staff_email: str

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"


class SieSpec(BaseModel):
    base_url_env: str
    api_key_env: str
    cache_dir: str
    models: dict[str, str]
    pii_labels: list[str]
    thresholds: dict[str, float]


class LlmProvider(BaseModel):
    name: str
    model: str
    via: str | None = None
    base_url_env: str | None = None
    api_key_env: str | None = None


class LlmSpec(BaseModel):
    providers: list[LlmProvider]
    temperature: float = 0
    max_tokens: int = 4096
    max_steps_per_role: int = 12
    token_budget_per_case: int = 200_000


class RetainedRecord(BaseModel):
    table: str
    keep: list[str]


class PolicySpec(BaseModel):
    identity_threshold: float
    trace_threshold: float
    max_patch_attempts: int
    write_allowlist: list[str]
    require_approval: list[str]
    kill_file: str
    retained_records: list[RetainedRecord] = Field(default_factory=list)
    holds_register: str


class PrSpec(BaseModel):
    fork_owner_env: str
    upstream: str
    never_target_upstream: bool = True


class Config(BaseModel):
    target: TargetSpec
    app: AppSpec
    stores_dir: str
    stores: dict[str, StoreSpec]
    discovery: dict[str, str]
    sie: SieSpec
    llm: LlmSpec
    policy: PolicySpec
    pr: PrSpec

    def path(self, rel: str) -> Path:
        p = Path(rel)
        return p if p.is_absolute() else ROOT / p

    @property
    def worktree(self) -> Path:
        return self.path(self.target.worktree_dir)

    @property
    def stores_path(self) -> Path:
        return self.path(self.stores_dir)

    def hash(self) -> str:
        return sha256_text(canonical_json(self.model_dump()))


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def pii_hash(text: str) -> str:
    """Keyed hash for anything derived from personal data that is published (emails, matched spans).

    Unsalted sha256 of an email is reversible by guessing; HMAC with a local key is not. The key
    lives in `.hash-key` (git-ignored) or `EP_HASH_KEY`, so hashes are stable on one machine only.
    """
    import hmac

    key = os.environ.get("EP_HASH_KEY")
    if not key:
        p = ROOT / ".hash-key"
        if not p.exists():
            p.write_text(os.urandom(32).hex(), encoding="utf-8")
        key = p.read_text(encoding="utf-8").strip()
    return "hmac-sha256:" + hmac.new(key.encode(), text.encode("utf-8"), hashlib.sha256).hexdigest()


def load_dotenv(path: Path | None = None) -> None:
    """Load KEY=VALUE lines into os.environ without overriding values already set."""
    path = path or ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


@lru_cache(maxsize=1)
def get_config(path: str | None = None) -> Config:
    load_dotenv()
    use_local_tmp()
    cfg_path = Path(path) if path else ROOT / "config.yaml"
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    return Config.model_validate(data)


def use_local_tmp() -> Path:
    """Keep temp files inside the workspace. Some sandboxes block the user temp folder."""
    import tempfile

    tmp = ROOT / ".tmp"
    tmp.mkdir(exist_ok=True)
    for k in ("TMP", "TEMP", "SQLITE_TMPDIR"):
        os.environ[k] = str(tmp)
    tempfile.tempdir = str(tmp)
    return tmp
