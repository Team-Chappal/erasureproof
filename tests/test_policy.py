from pathlib import Path

import pytest

from erasureproof.policy.approval import Approver, approval_binding
from erasureproof.policy.rules import (
    PolicyDenied,
    check_write_path,
    kill_engaged,
    validate_command_text,
    validate_diff,
    validate_sql,
)

ALLOW = ["src/oscar/apps/**", "tests/integration/erasure/**"]


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM auth_user",
        "delete from auth_user;",
        "UPDATE order_order SET guest_email = ''",
        "DROP TABLE order_order",
        "DELETE FROM auth_user WHERE 1=1",
        "DELETE FROM auth_user WHERE id = 3",  # literal, not a bound parameter
        "DELETE FROM a WHERE id = ?; DROP TABLE b",
        "DELETE FROM a WHERE id = ? -- comment",
        "INSERT INTO a VALUES (?)",
        "SELECT * FROM auth_user",
    ],
)
def test_destructive_or_unscoped_sql_is_rejected(sql):
    with pytest.raises(PolicyDenied):
        validate_sql(sql)


def test_scoped_parameterised_sql_is_allowed():
    assert validate_sql("UPDATE order_shippingaddress SET first_name = ? WHERE id = ?").startswith("UPDATE")
    assert validate_sql("DELETE FROM django_session WHERE session_key = ?")


@pytest.mark.parametrize("text", ["rm -rf /", "git reset --hard", "git push --force origin main", "git clean -fdx",
                                  "tests/ && git reset --hard HEAD~3"])
def test_destructive_shell_text_rejected(text):
    with pytest.raises(PolicyDenied):
        validate_command_text(text)


def test_allowlist_rejects_escape_and_outside_paths(tmp_path: Path):
    (tmp_path / "src/oscar/apps/x").mkdir(parents=True)
    assert check_write_path(tmp_path, "src/oscar/apps/x/a.py", ALLOW) == "src/oscar/apps/x/a.py"
    for bad in ["../outside.py", "src/oscar/apps/../../../setup.py", "setup.py", "C:/Windows/x.py", "/etc/passwd",
                "src\\oscar\\..\\..\\..\\x.py"]:
        with pytest.raises(PolicyDenied):
            check_write_path(tmp_path, bad, ALLOW)


def test_diff_rules(tmp_path: Path):
    ok = "--- a/src/oscar/apps/c/u.py\n+++ b/src/oscar/apps/c/u.py\n@@ -1 +1 @@\n-x\n+y\n"
    assert validate_diff(tmp_path, ok, ALLOW) == ["src/oscar/apps/c/u.py"]
    outside = ok.replace("src/oscar/apps/c/u.py", "setup.py")
    deleting = "--- a/src/oscar/apps/c/u.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-x\n"
    weaken = ("--- a/tests/integration/erasure/test_a.py\n+++ b/tests/integration/erasure/test_a.py\n"
              "@@ -1,2 +1 @@\n-def test_leak():\n-    assert False\n+pass\n")
    skip = ("--- a/tests/integration/erasure/test_a.py\n+++ b/tests/integration/erasure/test_a.py\n"
            "@@ -1 +1,2 @@\n+@pytest.mark.skip\n def test_leak():\n")
    for bad in (outside, deleting, weaken, skip):
        with pytest.raises(PolicyDenied):
            validate_diff(tmp_path, bad, ALLOW)


def test_kill_switch(tmp_path: Path, monkeypatch):
    kill = tmp_path / "KILL"
    monkeypatch.delenv("EP_KILL", raising=False)
    assert not kill_engaged(kill)
    kill.write_text("x")
    assert kill_engaged(kill)
    kill.unlink()
    monkeypatch.setenv("EP_KILL", "1")
    assert kill_engaged(kill)


def test_approval_is_bound_to_payload():
    a = Approver("auto").request("apply_patch", "src/x.py", "diff-1", "s")
    b = Approver("auto").request("apply_patch", "src/x.py", "diff-2", "s")
    assert a.granted and a.binding != b.binding
    assert a.binding == approval_binding("apply_patch", "src/x.py", a.payload_sha256)
    assert not Approver("deny").request("apply_patch", "src/x.py", "diff-1", "s").granted
