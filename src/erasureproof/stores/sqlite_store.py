"""S1: the shop's SQLite database. Every text column of every table, schema discovered at scan time."""

from __future__ import annotations

import base64
import json
import sqlite3
import zlib
from collections.abc import Iterator
from pathlib import Path

from erasureproof.stores.base import Health, Record, StoreAdapter, StoreError

SESSION_FIELD = "session_data#decoded"


def decode_django_session(data: str) -> str | None:
    """Decode Django's signed session payload without the secret (we read, we do not trust)."""
    try:
        payload = data.split(":", 1)[0]
        compressed = payload.startswith(".")
        payload = payload.lstrip(".")
        raw = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
        if compressed:
            raw = zlib.decompress(raw)
        return json.dumps(json.loads(raw), ensure_ascii=False, sort_keys=True)
    except Exception:
        return None


def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def iter_sqlite_records(store: str, path: Path, prefix: str = "") -> Iterator[Record]:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
        for table in sorted(tables):
            if table.startswith("sqlite_"):
                continue
            cols = [r[1] for r in con.execute(f"pragma table_info({quote_ident(table)})")]
            sel = ", ".join(quote_ident(c) for c in cols)
            for row in con.execute(f"select rowid, {sel} from {quote_ident(table)}"):
                rowid = row[0]
                for col, val in zip(cols, row[1:], strict=True):
                    if not isinstance(val, str) or not val.strip():
                        continue
                    yield Record(store, f"{prefix}{table}:{rowid}:{col}", col, val)
                    if table == "django_session" and col == "session_data":
                        decoded = decode_django_session(val)
                        if decoded:
                            yield Record(store, f"{prefix}{table}:{rowid}:{SESSION_FIELD}", SESSION_FIELD, decoded)
    finally:
        con.close()


def parse_location(location: str) -> tuple[str, int, str]:
    table, rowid, col = location.split(":", 2)
    return table, int(rowid), col


class SqliteAdapter(StoreAdapter):
    @property
    def path(self) -> Path:
        return Path(self.spec.path)

    def health(self) -> Health:
        if not self.path.exists():
            return Health(False, f"database file missing: {self.path.name}")
        try:
            con = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)
            con.execute("select 1 from sqlite_master").fetchone()
            con.close()
            return Health(True)
        except sqlite3.Error as e:
            return Health(False, f"sqlite error: {e}")

    def records(self) -> Iterator[Record]:
        yield from iter_sqlite_records(self.name, self.path)

    def connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def rewrite(self, location: str, new_text: str) -> None:
        table, rowid, col = parse_location(location)
        if col == SESSION_FIELD:
            raise StoreError("decoded session view is read-only; delete the session row instead")
        self._check(table, col)
        with self.connect() as con:
            cur = con.execute(
                f"update {quote_ident(table)} set {quote_ident(col)} = ? where rowid = ?", (new_text, rowid)
            )
            if cur.rowcount != 1:
                raise StoreError(f"rewrite matched {cur.rowcount} rows at {location}")

    def delete(self, location: str) -> None:
        table, rowid, _ = parse_location(location)
        self._check(table, None)
        with self.connect() as con:
            cur = con.execute(f"delete from {quote_ident(table)} where rowid = ?", (rowid,))
            if cur.rowcount != 1:
                raise StoreError(f"delete matched {cur.rowcount} rows at {location}")

    def _check(self, table: str, col: str | None) -> None:
        with self.connect() as con:
            tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
            if table not in tables:
                raise StoreError(f"unknown table {table}")
            if col is not None:
                cols = {r[1] for r in con.execute(f"pragma table_info({quote_ident(table)})")}
                if col not in cols:
                    raise StoreError(f"unknown column {table}.{col}")
