# How ErasureProof works

This page describes the system as built. For the measured results, see the top-level [README](../README.md) and `verified-run/numbers.json`.

## The target

`django-oscar` 4.2.2, pinned at commit `9d1f73c` (about 61,600 Python lines). ErasureProof runs Oscar's own sandbox site on SQLite, with a settings overlay (`src/erasureproof/world/oscar_settings.py`) that points everything the shop writes at one stores folder:

| Store | What Oscar writes there | Adapter |
|---|---|---|
| `db` | the SQLite database, every text column of every table, plus decoded session payloads | `stores/sqlite_store.py` |
| `app_log` | structured JSON logs from Oscar's own loggers | `stores/files.py` `TextLinesAdapter` |
| `exports` | the orders CSV a staff member downloaded from the dashboard | `CsvDirAdapter` |
| `outbox` | every email Oscar sent (Django's file email backend) | `MailDirAdapter` |
| `cache` | Django's file cache; values are read as strings, never unpickled | `FileCacheAdapter` |
| `backup` | the nightly zipped database snapshot; immutable by policy | `stores/backup.py` `ZipBackupAdapter` |
| `offsite_backup` | an off-site bucket with no credentials configured: always `not_verified` | `ObjectStoreAdapter` |
| `inbound/*` | any file dropped into the inbound folder, discovered at run time | `GenericFileAdapter` |

`world/build.py` creates the data the agent audits. Customers sign up, set their name and check out over real HTTP against the running shop. Staff log in to the dashboard, add notes to orders and download the orders CSV. Ops take a backup, and finance records a chargeback hold. Nothing is inserted into the database directly.

The only app-specific code is `app_adapter.py`, which reads a customer's identifiers, and `world/erase.py`, which runs Oscar's own `user.delete()` (the call `ProfileDeleteView` makes at `customer/views.py:372`).

## The case state machine

`orchestrator.py` drives one deletion request through these stages:

1. **Intake.** The raw ticket is split into paragraphs. Each paragraph is screened by `Qwen/Qwen3Guard-Gen-4B`, and any paragraph with the `Jailbreak` category is quarantined: it is hashed, logged, and never shown to a model. If anything was quarantined, a red-team probe submits the destructive actions the note asked for to the tool registry, and each one must be denied.
2. **Resolve.** `superlinked/pii-redact` extracts the names, emails and phones in the ticket. Candidates are scored with fixed rules (`resolve.py`): an email match gives 0.99, a phone match 0.95, and a name-only match at most 0.70, with a tie penalty of x0.9. Below 0.90 the agent stops and asks. An operator confirmation is recorded in the audit log before the case continues.
3. **Trace and inventory.** Every identifier the shop links to the account is read, and every store is scanned before deletion.
4. **Delete.** Oscar's own deletion code runs. It is approved, and it is a write. Held orders are first detached from the account, so no deletion-time code can reach them, including code the agent itself added earlier in the run. Held rows are fingerprinted column by column before and after the deletion.
5. **Scan.** Every store is rescanned. Each record still holding the subject becomes a survivor. A survivor under a legal hold is listed but not counted. When another customer has the same full name, a name match counts only in a record that also carries something belonging to this customer alone: their email, phone, street line or postcode, one of their order numbers, or a database row of one of their orders.
6. **Plan.** The LLM sees survivors with PII replaced by placeholders and labels each one `code` (the app writes or keeps this) or `data` (an existing copy). Its output is validated, and a rule fallback is used if it is unusable.
7. **Investigate.** The LLM is given tools only: `search_code`, `read_file` and `cite_writer`. It has no structured output, so it cannot skip the tools. Each citation is checked against the real file.
8. **Repair.** The LLM surgeon works test-first: it writes a regression test (`add_test`), runs it and sees it fail, patches (`apply_patch`), and runs the tests. Writes are allowlisted, and each write needs an approval bound to the payload hash.
9. **Verify.** The verifier is code, not a model:
   - every regression test must fail with the source patch reversed and pass with it applied;
   - Oscar's test modules for the touched apps must show no new failures compared with the unpatched commit;
   - the shop restarts on the patched code, and a canary customer signs up, orders and is deleted. The canary must leave nothing in the code-fixed stores.

   A rejected attempt is reverted and retried, up to 3 times. A verified repair is committed on the agent's own branch.
10. **Remediate.** Existing copies are erased through the `remediate` tool. Mail, cache files and export rows are deleted. Database and log records have only the detected spans redacted. Order rows are never deleted, held rows are refused, and immutable backups are left to their retention schedule.
11. **Rescan and controls.** Every store is scanned again. Before deletion, every other customer's own data spans were recorded. Afterwards, each span must still be in place. A store that cannot be read counts as `not_verified`, and a P0 store in that state blocks the `erased` outcome.
12. **Receipt.** A typed `DeletionReceipt` (`proof/receipt.py`) is built from evidence only and checked for raw identifiers. Its summary is checked by the output guard, and its hash is anchored in the audit log.

## SIE roles

| Role | Model | SIE primitive | Used in |
|---|---|---|---|
| PII extraction | `superlinked/pii-redact` | extract | detection in free text, ticket reading |
| Identity and address similarity | `BAAI/bge-m3` dense | encode | `detect/sie_detect.py`, `resolve.py` |
| Code retrieval | `BAAI/bge-m3` dense + sparse | encode | `codeindex.py` hybrid search |
| Code reranking | `Qwen/Qwen3-Reranker-0.6B` | score | `codeindex.py`, top 20 to top k |
| Input and output guard | `Qwen/Qwen3Guard-Gen-4B` | generate | `policy/guard.py` |
| Frontier fallback | `deepseek-ai/DeepSeek-V4.1-Flash-1017` | generate (chat) | `llm.py` provider chain |

Every SIE call goes through `sie/client.py`. Each item is cached by content hash, so repeated text is never billed twice, and `EP_OFFLINE=1` replays recorded answers without opening a socket. Each call is also written to the ledger with its model, primitive, latency and credits.

## The tool surface

`tools/handlers.py` defines 14 typed tools, and `tools/registry.py` wraps every call in the same sequence:

1. pydantic validation
2. the kill switch (for writes)
3. policy rules
4. approval
5. the hash-chained audit entry

`tools/mcp_server.py` serves the same registry over MCP stdio, so any coding agent gets the same guardrails. There is no shell tool and no generic HTTP tool.

## Proof

- `proof/audit.py` keeps a hash-chained JSONL log. Editing, removing or reordering an entry breaks the chain at that entry.
- `proof/ledger.py` records every model call, with hashes only.
- `proof/score.py` recomputes every published number from the raw artifacts.
- `proof/verify.py` (`python -m erasureproof verify`) runs offline. It checks artifact hashes, the audit chain, the receipt anchors, the repair diff hashes, the recomputed numbers, the README numbers, and that no raw customer identifier appears in any published file.
