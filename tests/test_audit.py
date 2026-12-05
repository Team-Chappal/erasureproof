from erasureproof.proof.audit import AuditLog, verify_chain


def _log(tmp_path, n=5):
    p = tmp_path / "audit.jsonl"
    log = AuditLog(p)
    for i in range(n):
        log.append(actor="t", tool="x", decision="allowed" if i % 2 else "denied", i=i)
    return p


def test_chain_verifies(tmp_path):
    ok, msg = verify_chain(_log(tmp_path))
    assert ok, msg


def test_audit_chain_detects_edit(tmp_path):
    p = _log(tmp_path)
    lines = p.read_text().splitlines()
    lines[2] = lines[2].replace('"denied"', '"allowed"')
    p.write_text("\n".join(lines) + "\n")
    ok, msg = verify_chain(p)
    assert not ok and "entry 3" in msg


def test_audit_chain_detects_removed_entry(tmp_path):
    p = _log(tmp_path)
    lines = p.read_text().splitlines()
    del lines[1]
    p.write_text("\n".join(lines) + "\n")
    assert not verify_chain(p)[0]


def test_audit_reopens_and_continues_chain(tmp_path):
    p = _log(tmp_path, 3)
    AuditLog(p).append(actor="t", tool="y", decision="allowed")
    assert verify_chain(p)[0]
