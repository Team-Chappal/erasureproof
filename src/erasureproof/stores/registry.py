"""Store discovery: the declared stores from config plus any file dropped into the inbound folder."""

from __future__ import annotations

from erasureproof.config import Config, StoreSpec
from erasureproof.stores.backup import ObjectStoreAdapter, ZipBackupAdapter
from erasureproof.stores.base import StoreAdapter
from erasureproof.stores.files import (
    CsvDirAdapter,
    FileCacheAdapter,
    GenericFileAdapter,
    MailDirAdapter,
    TextLinesAdapter,
)
from erasureproof.stores.sqlite_store import SqliteAdapter

ADAPTERS: dict[str, type[StoreAdapter]] = {
    "sqlite": SqliteAdapter,
    "text_lines": TextLinesAdapter,
    "csv_dir": CsvDirAdapter,
    "mail_dir": MailDirAdapter,
    "file_cache": FileCacheAdapter,
    "zip_backup": ZipBackupAdapter,
    "object_store": ObjectStoreAdapter,
    "generic_file": GenericFileAdapter,
}


def discover_stores(cfg: Config) -> dict[str, StoreAdapter]:
    stores: dict[str, StoreAdapter] = {}
    for name, spec in cfg.stores.items():
        resolved = spec.model_copy(update={"path": str(cfg.path(spec.path)) if spec.path else None})
        stores[name] = ADAPTERS[spec.adapter](name=name, spec=resolved)
    inbound = cfg.path(cfg.discovery["inbound"])
    if inbound.exists():
        for f in sorted(p for p in inbound.rglob("*") if p.is_file()):
            name = f"inbound/{f.relative_to(inbound).as_posix()}"
            # Discovered files start as P0: a store nobody declared is the riskiest kind.
            spec = StoreSpec(adapter="generic_file", path=str(f), priority="P0")
            stores[name] = GenericFileAdapter(name=name, spec=spec, origin="discovered")
    return stores
