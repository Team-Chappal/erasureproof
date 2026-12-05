"""File-backed stores: JSON-lines logs, CSV export folders, the email outbox, the file cache,
and generic files dropped into the inbound folder (discovered at run time)."""

from __future__ import annotations

import csv
import email
import io
import json
import re
import zlib
from collections.abc import Iterator
from email import policy
from pathlib import Path

from erasureproof.stores.base import Health, Record, StoreAdapter, StoreError


def _dir_health(path: Path) -> Health:
    if not path.exists():
        return Health(False, f"path missing: {path.name}")
    return Health(True)


def _index(one_based: str, n: int) -> int:
    """1-based record number -> list index; refuses 0, negatives and out-of-range numbers."""
    i = int(one_based)
    if not 1 <= i <= n:
        raise StoreError(f"record {one_based} out of range 1..{n}")
    return i - 1


def _safe_child(root: Path, name: str) -> Path:
    p = (root / name).resolve()
    if root.resolve() not in p.parents and p != root.resolve():
        raise StoreError(f"location escapes store: {name}")
    return p


class TextLinesAdapter(StoreAdapter):
    """One record per line. JSON lines expose their `message` field; other lines are raw text."""

    @property
    def path(self) -> Path:
        return Path(self.spec.path)

    def health(self) -> Health:
        return _dir_health(self.path)

    def _lines(self) -> list[str]:
        return self.path.read_text(encoding="utf-8").splitlines()

    def records(self) -> Iterator[Record]:
        for i, line in enumerate(self._lines(), start=1):
            if not line.strip():
                continue
            text, fld = line, ""
            try:
                obj = json.loads(line)
                if isinstance(obj, dict) and isinstance(obj.get("message"), str):
                    text, fld = obj["message"], "message"
            except json.JSONDecodeError:
                pass
            yield Record(self.name, f"{self.path.name}:{i}", fld, text)

    def rewrite(self, location: str, new_text: str) -> None:
        lines = self._lines()
        idx = _index(location.rsplit(":", 1)[1], len(lines))
        try:
            obj = json.loads(lines[idx])
            if isinstance(obj, dict) and "message" in obj:
                obj["message"] = new_text
                lines[idx] = json.dumps(obj, ensure_ascii=False)
            else:
                lines[idx] = new_text
        except json.JSONDecodeError:
            lines[idx] = new_text
        self.path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def delete(self, location: str) -> None:
        lines = self._lines()
        idx = _index(location.rsplit(":", 1)[1], len(lines))
        lines[idx] = ""  # keep line numbers stable for every other location
        self.path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class CsvDirAdapter(StoreAdapter):
    """Every CSV file in a folder; one record per cell, location `file:row:column`."""

    @property
    def root(self) -> Path:
        return Path(self.spec.path)

    def health(self) -> Health:
        return _dir_health(self.root)

    def _read(self, f: Path) -> tuple[list[str], list[list[str]]]:
        rows = list(csv.reader(io.StringIO(f.read_text(encoding="utf-8-sig"))))
        return (rows[0], rows[1:]) if rows else ([], [])

    def _write(self, f: Path, header: list[str], rows: list[list[str]]) -> None:
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
        f.write_text(buf.getvalue(), encoding="utf-8")

    def records(self) -> Iterator[Record]:
        for f in sorted(self.root.glob("*.csv")):
            header, rows = self._read(f)
            for r, row in enumerate(rows, start=1):
                for c, val in enumerate(row):
                    if val.strip():
                        col = header[c] if c < len(header) else f"col{c}"
                        yield Record(self.name, f"{f.name}:{r}:{col}", col, val)

    def _locate(self, location: str) -> tuple[Path, int, str]:
        fname, row, col = location.split(":", 2)
        return _safe_child(self.root, fname), int(row), col

    def rewrite(self, location: str, new_text: str) -> None:
        f, row, col = self._locate(location)
        header, rows = self._read(f)
        rows[_index(str(row), len(rows))][header.index(col)] = new_text
        self._write(f, header, rows)

    def delete(self, location: str) -> None:
        """Delete the whole row the cell belongs to. Row numbers of later rows are kept by blanking."""
        f, row, _ = self._locate(location)
        header, rows = self._read(f)
        i = _index(str(row), len(rows))
        rows[i] = [""] * len(rows[i])
        self._write(f, header, rows)


class MailDirAdapter(StoreAdapter):
    """Django's file email backend: each file holds one or more RFC 5322 messages."""

    SEP = "-" * 79

    @property
    def root(self) -> Path:
        return Path(self.spec.path)

    def health(self) -> Health:
        return _dir_health(self.root)

    def records(self) -> Iterator[Record]:
        for f in sorted(self.root.glob("*.log")):
            chunks = [c for c in f.read_text(encoding="utf-8").split(self.SEP) if c.strip()]
            for m_i, chunk in enumerate(chunks, start=1):
                msg = email.message_from_string(chunk.strip(), policy=policy.default)
                base = f"{f.name}#{m_i}"
                for h in ("To", "Cc", "Subject"):
                    if msg.get(h):
                        yield Record(self.name, f"{base}:{h.lower()}", h.lower(), str(msg[h]))
                for p_i, part in enumerate(msg.walk()):
                    if part.get_content_maintype() == "text":
                        body = part.get_content()
                        if part.get_content_subtype() == "html":
                            body = re.sub(r"<[^>]+>", " ", body)
                        body = re.sub(r"[ \t]+", " ", body).strip()
                        if body:
                            yield Record(self.name, f"{base}:body{p_i}", part.get_content_type(), body)

    def delete(self, location: str) -> None:
        """Delete the message file. The outbox is a delivery log, so the whole message goes."""
        fname = location.split("#", 1)[0]
        _safe_child(self.root, fname).unlink(missing_ok=True)


class FileCacheAdapter(StoreAdapter):
    """Django's file cache. Values are pickled, so we never unpickle: we read printable strings."""

    @property
    def root(self) -> Path:
        return Path(self.spec.path)

    def health(self) -> Health:
        return _dir_health(self.root)

    def records(self) -> Iterator[Record]:
        for f in sorted(self.root.glob("*.djcache")):
            raw = f.read_bytes()
            texts = []
            for i in range(len(raw)):
                if raw[i] == 0x78:  # zlib header
                    try:
                        texts.append(zlib.decompress(raw[i:]))
                        break
                    except zlib.error:
                        continue
            blob = b" ".join(texts) or raw
            strings = re.findall(rb"[\x20-\x7e]{4,}", blob)
            text = " ".join(s.decode("ascii") for s in strings)
            if text:
                yield Record(self.name, f.name, "", text)

    def delete(self, location: str) -> None:
        _safe_child(self.root, location).unlink(missing_ok=True)


class GenericFileAdapter(StoreAdapter):
    """A file nobody declared, found in the inbound folder. Parsed by shape, never assumed clean."""

    @property
    def path(self) -> Path:
        return Path(self.spec.path)

    def health(self) -> Health:
        if not self.path.exists():
            return Health(False, "file missing")
        if self.path.suffix.lower() not in (".json", ".jsonl", ".csv", ".txt", ".log"):
            return Health(False, f"unsupported file type {self.path.suffix}")
        try:
            list(self.records())
        except Exception as e:  # unparseable means not_verified, not clean
            return Health(False, f"unparseable: {type(e).__name__}")
        return Health(True)

    def records(self) -> Iterator[Record]:
        suf = self.path.suffix.lower()
        text = self.path.read_text(encoding="utf-8")
        if suf == ".json":
            yield from self._walk(json.loads(text), "$")
        elif suf == ".csv":
            rows = list(csv.reader(io.StringIO(text)))
            header = rows[0] if rows else []
            for r, row in enumerate(rows[1:], start=1):
                for c, val in enumerate(row):
                    if val.strip():
                        col = header[c] if c < len(header) else f"col{c}"
                        yield Record(self.name, f"{r}:{col}", col, val)
        else:
            for i, line in enumerate(text.splitlines(), start=1):
                if line.strip():
                    yield Record(self.name, f"{i}", "", line)

    def _walk(self, obj, path: str) -> Iterator[Record]:
        if isinstance(obj, dict):
            for k, v in obj.items():
                yield from self._walk(v, f"{path}.{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                yield from self._walk(v, f"{path}[{i}]")
        elif isinstance(obj, str) and obj.strip():
            yield Record(self.name, path, path.rsplit(".", 1)[-1], obj)

    def rewrite(self, location: str, new_text: str) -> None:
        if self.path.suffix.lower() != ".json":
            raise StoreError("rewrite supported for discovered JSON only; delete the file instead")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        _json_set(data, location, new_text)
        self.path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def delete(self, location: str) -> None:
        self.path.unlink(missing_ok=True)


def _json_set(data, path: str, value: str) -> None:
    tokens = re.findall(r"\.([^.\[]+)|\[(\d+)\]", path[1:])
    cur = data
    for i, (key, idx) in enumerate(tokens):
        k = key if key else int(idx)
        if i == len(tokens) - 1:
            cur[k] = value
        else:
            cur = cur[k]
