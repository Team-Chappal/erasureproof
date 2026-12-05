import json
import sqlite3

import pytest

from erasureproof.config import StoreSpec
from erasureproof.detect.baseline import baseline_detect
from erasureproof.detect.identity import Identity, deobfuscate_email, norm_phone
from erasureproof.stores.backup import ObjectStoreAdapter
from erasureproof.stores.base import StoreError
from erasureproof.stores.files import CsvDirAdapter, GenericFileAdapter, TextLinesAdapter
from erasureproof.stores.sqlite_store import SqliteAdapter, decode_django_session
from erasureproof.workspace import redact

ALICE = Identity(
    "alice",
    ["alice.murphy@example.test"],
    ["0161 496 0123"],
    ["Alice"],
    ["Murphy"],
    ["Flat 4, 12 Rosewood Lane"],
    ["Manchester"],
    ["M14 5TQ"],
).normalized()


def test_normalisers():
    assert norm_phone("+44 161 496 0123") == norm_phone("0161-496-0123") == "01614960123"
    assert deobfuscate_email("alice dot murphy at example dot test") == "alice.murphy@example.test"


def test_baseline_finds_structured_and_exact_but_not_obfuscated(tmp_path):
    db = tmp_path / "s.sqlite"
    con = sqlite3.connect(db)
    con.execute("create table addr (first_name text, last_name text, line1 text, phone_number text)")
    con.execute("insert into addr values ('Alice', 'Murphy', 'Flat 4, 12 Rosewood Lane', '+441614960123')")
    con.execute("create table note (message text)")
    con.execute("insert into note values ('reach her at alice dot murphy at example dot test')")
    con.commit()
    con.close()
    st = SqliteAdapter(name="db", spec=StoreSpec(adapter="sqlite", path=str(db)))
    hits = baseline_detect(list(st.records()), ALICE)
    locs = {h.location for h in hits}
    assert {"addr:1:first_name", "addr:1:last_name", "addr:1:line1", "addr:1:phone_number"} <= locs
    assert "note:1:message" not in locs  # the gap SIE closes


def test_other_customer_is_not_matched(tmp_path):
    f = tmp_path / "x.csv"
    f.write_text("email,name\ndave.okafor@example.test,Dave Okafor\n")
    st = CsvDirAdapter(name="exports", spec=StoreSpec(adapter="csv_dir", path=str(tmp_path)))
    assert baseline_detect(list(st.records()), ALICE) == []


def test_sqlite_rewrite_is_scoped_to_one_row(tmp_path):
    db = tmp_path / "s.sqlite"
    con = sqlite3.connect(db)
    con.execute("create table t (v text)")
    con.executemany("insert into t values (?)", [("a",), ("b",)])
    con.commit()
    con.close()
    st = SqliteAdapter(name="db", spec=StoreSpec(adapter="sqlite", path=str(db)))
    st.rewrite("t:1:v", "[erased]")
    assert [r.text for r in st.records()] == ["[erased]", "b"]
    with pytest.raises(StoreError):
        st.rewrite("t:1:nope", "x")
    with pytest.raises(StoreError):
        st.rewrite("missing:1:v", "x")


def test_jsonl_log_rewrite_keeps_structure(tmp_path):
    p = tmp_path / "app.jsonl"
    p.write_text(json.dumps({"level": "INFO", "message": "Sending email to alice.murphy@example.test"}) + "\n")
    st = TextLinesAdapter(name="app_log", spec=StoreSpec(adapter="text_lines", path=str(p)))
    rec = next(st.records())
    hits = baseline_detect([rec], ALICE)
    st.rewrite(rec.location, redact(rec.text, hits, "[erased]"))
    line = json.loads(p.read_text().splitlines()[0])
    assert line == {"level": "INFO", "message": "Sending email to [erased]"}


def test_discovered_file_unparseable_is_not_verified(tmp_path):
    p = tmp_path / "broken.json"
    p.write_text("{not json")
    st = GenericFileAdapter(
        name="inbound/broken.json", spec=StoreSpec(adapter="generic_file", path=str(p)), origin="discovered"
    )
    assert not st.health().ok


def test_object_store_without_credentials_is_not_verified(monkeypatch):
    monkeypatch.delenv("EP_OFFSITE_KEY", raising=False)
    st = ObjectStoreAdapter(
        name="offsite", spec=StoreSpec(adapter="object_store", bucket="b", credentials_env="EP_OFFSITE_KEY")
    )
    h = st.health()
    assert not h.ok and "credentials missing" in h.reason


def test_django_session_decoding():
    import base64
    import zlib

    payload = json.dumps({"checkout_data": {"shipping": {"first_name": "Alice"}}}).encode()
    signed = "." + base64.urlsafe_b64encode(zlib.compress(payload)).decode().rstrip("=") + ":ts:sig"
    assert "Alice" in decode_django_session(signed)


def test_shared_name_needs_an_anchor(tmp_path):
    """Review finding 8: two customers called Bob Smith. A name alone must not pull in the other Bob."""
    from erasureproof.detect.scan import scan_store

    f = tmp_path / "orders.csv"
    f.write_text(
        "Order number,Customer email address,Deliver to name\n"
        "100002,bob.smith@example.test,Bob Smith\n"
        "100003,rob.smith.bristol@example.test,Bob Smith\n"
    )
    st = CsvDirAdapter(name="exports", spec=StoreSpec(adapter="csv_dir", path=str(tmp_path)))
    bob_a = Identity(
        "bob_a",
        ["bob.smith@example.test"],
        [],
        ["Bob"],
        ["Smith"],
        ["3 Mill Street"],
        ["Leeds"],
        ["LS1 4AP"],
        order_numbers=["100002"],
    ).normalized()
    unique = scan_store(st, bob_a, baseline_detect)
    assert any(h.location.startswith("orders.csv:2") for h in unique.hits)  # without the flag, both rows match
    bob_a.shared_name = True
    res = scan_store(st, bob_a, baseline_detect)
    rows = {h.location.split(":")[1] for h in res.hits}
    assert rows == {"1"}  # only Bob A's own row (anchored by his email and order number)


def test_record_numbers_out_of_range_are_refused(tmp_path):
    p = tmp_path / "app.jsonl"
    p.write_text('{"message": "a"}\n{"message": "b"}\n')
    st = TextLinesAdapter(name="app_log", spec=StoreSpec(adapter="text_lines", path=str(p)))
    for bad in ("app.jsonl:0", "app.jsonl:-1", "app.jsonl:9"):
        with pytest.raises(StoreError):
            st.rewrite(bad, "x")
    assert p.read_text().splitlines()[1] == '{"message": "b"}'
