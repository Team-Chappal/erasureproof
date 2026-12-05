"""S6 backups: a local zip of database snapshots (immutable), and an off-site object store."""

from __future__ import annotations

import os
import shutil
import tempfile
import zipfile
from collections.abc import Iterator
from datetime import date, timedelta
from pathlib import Path

from erasureproof.stores.base import Health, ImmutableStore, Record, StoreAdapter
from erasureproof.stores.sqlite_store import iter_sqlite_records


class ZipBackupAdapter(StoreAdapter):
    """Read-only. Backups are immutable by policy; they expire on their retention schedule."""

    @property
    def root(self) -> Path:
        return Path(self.spec.path)

    def health(self) -> Health:
        if not self.root.exists():
            return Health(False, "backup folder missing")
        return Health(True)

    def archives(self) -> list[Path]:
        return sorted(self.root.glob("*.zip"))

    def expiry(self, archive: Path) -> str | None:
        """Archive names carry their date: oscar-YYYY-MM-DD.zip."""
        try:
            d = date.fromisoformat(archive.stem.split("-", 1)[1])
        except (IndexError, ValueError):
            return None
        return (d + timedelta(days=self.spec.retention_days or 0)).isoformat()

    def records(self) -> Iterator[Record]:
        tmp_root = Path(os.environ.get("TMP", tempfile.gettempdir()))
        for arc in self.archives():
            with zipfile.ZipFile(arc) as zf:
                for member in zf.namelist():
                    if not member.endswith(".sqlite"):
                        continue
                    tmp = Path(tempfile.mkdtemp(dir=tmp_root))
                    try:
                        extracted = Path(zf.extract(member, tmp))
                        yield from iter_sqlite_records(self.name, extracted, prefix=f"{arc.name}!{member}!")
                    finally:
                        shutil.rmtree(tmp, ignore_errors=True)

    def rewrite(self, location: str, new_text: str) -> None:
        raise ImmutableStore("backups are immutable; they are purged by the retention schedule")

    def delete(self, location: str) -> None:
        raise ImmutableStore("backups are immutable; they are purged by the retention schedule")


class ObjectStoreAdapter(StoreAdapter):
    """An off-site bucket. Without credentials we cannot read it, so it is reported, never assumed clean."""

    def health(self) -> Health:
        env = self.spec.credentials_env or ""
        if not os.environ.get(env):
            return Health(False, f"credentials missing ({env} not set) for bucket {self.spec.bucket}")
        return Health(False, "object-store reader not implemented in this build")

    def records(self) -> Iterator[Record]:
        return iter(())
