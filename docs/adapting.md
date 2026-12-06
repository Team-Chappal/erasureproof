# Pointing ErasureProof at your own app

The agent loop, the guardrails, the SIE detectors, the verifier and the proof bundle are all generic. What you supply is a description of where your app keeps data, and three small functions that know your schema. This page lists everything that is Oscar-specific today, so nothing is hidden.

## 1. Declare your stores (`config.yaml`)

```yaml
stores:
  db:        {adapter: sqlite,     path: /srv/app/db.sqlite3, priority: P0}
  app_log:   {adapter: text_lines, path: /var/log/app/app.jsonl, priority: P0}
  exports:   {adapter: csv_dir,    path: /mnt/shared/exports, priority: P0}
  outbox:    {adapter: mail_dir,   path: /var/spool/app-mail, priority: P0}
  backup:    {adapter: zip_backup, path: /backups, priority: P1, immutable: true, retention_days: 30}
discovery:
  inbound: /mnt/shared/inbound      # any file dropped here is scanned too, with no code change
```

The adapters that ship are `sqlite`, `text_lines` (plain or JSON-lines logs), `csv_dir`, `mail_dir` (RFC 5322 files), `file_cache`, `zip_backup`, `object_store` (reported as not verified without credentials) and `generic_file` (JSON, JSONL, CSV, text). A new store kind is one class implementing `health()`, `records()`, `rewrite()` and `delete()` (`stores/base.py`).

## 2. Teach it your schema (`app_adapter.py`)

| Function | What it returns | Oscar version |
|---|---|---|
| `list_customers(db)` | every account with email, name, phones, order numbers | reads `auth_user`, `order_order`, `order_shippingaddress` |
| `trace_identity(db, user_id)` | every identifier the app links to one account | user row, order addresses, address book |
| `linked_row_keys(db, orders)` | database rows that belong to that customer's records | order, addresses, notes, lines |

`policy/holds.py` maps a legal hold to the rows it covers (`ORDER_TABLES`). `world/erase.py` runs your app's own deletion code; for Django that is `user.delete()`.

## 3. Tell the surgeon where it may write

`target` and `policy.write_allowlist` in `config.yaml` name the repository, its pinned commit, the source paths the agent may patch, the directory for new regression tests, and the test modules that must stay green. The verifier runs those modules with and without each patch.

## 4. What stays the same

Everything else stays the same: ticket intake and the guard, identity resolution, SIE detection and attribution, the planner, investigator and surgeon, the verifier's three checks, remediation with holds and retained records, the receipt, `verify`, and the MCP server.

## What is still Oscar-shaped

- `CODE_FIXABLE_STORES` in `orchestrator.py` is `("db", "app_log")`: the stores whose contents the application itself writes.
- The canary replay in `agents/verifier.py` drives Oscar's sign-up and checkout over HTTP (`world/traffic.py`). For another app, write the equivalent `register()` and `buy()`.
- `world/` builds the demo shop and its traffic. A real deployment does not need it.

A second app is the next milestone. Until it exists, the README claims one app demonstrated, not "any app".
