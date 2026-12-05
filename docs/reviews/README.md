# Independent reviews

[`2026-12-06-004332-pr-local.md`](2026-12-06-004332-pr-local.md) is an independent behavioural review of the agent code, written before the published run. Its verdict was NEEDS_CHANGES. Every finding listed below was fixed and covered by a test before `verified-run/` was produced.

| Finding | Fix | Test |
|---|---|---|
| Rename/copy sections in a diff escaped the allowlist | `git apply --numstat --summary` is authoritative; rename, copy, mode and binary sections are refused | `test_rename_sections_cannot_escape_the_allowlist` |
| `run_sql` WHERE and hold checks could be bypassed | a strict single-row grammar; holds and retained records are checked on the exact row | `test_destructive_or_unscoped_sql_is_rejected` |
| Hold check skipped for `order_order:07` | locations are canonicalised before the hold lookup; database writes are refused before a subject is traced | `test_held_rows_refused_whatever_the_spelling`, `test_database_writes_refused_without_a_traced_subject` |
| The agent's own fix could anonymise a held order | held orders are detached before deletion and fingerprinted before and after | Carol's receipt in `verified-run/` |
| Kill switch was checked only when a call started | rechecked after approval, per remediation item, and before commits, patch round-trips, the canary and the PR push | `test_kill_switch_blocks_every_write` |
| Regression tests could be rewritten, skipped or xfailed; `conftest.py` could be written | committed tests are immutable; skip and xfail markers and test-runner config are refused | `test_skip_and_xfail_markers_are_refused`, `test_conftest_cannot_be_written` |
| Bob A's case matched Bob B by name | a shared name counts only next to an anchor that is that customer's alone; every other customer is a control, checked span by span | `test_shared_name_needs_an_anchor`; Bob's receipt |
| A store that fails to read could be reported clean | it is `not_verified`, and a P0 store in that state blocks `erased` | receipt logic in `orchestrator.finish` |
| The verifier did not check that the patch was restored after reversing it | the restore is checked, and the attempt is rejected if it fails | `agents/verifier.py` |
| A test failing on an import error counted as "fails without the patch" | import and setup failures are classified as failing for the wrong reason | `run_pytest(...)["wrong_reason"]` |
| `verify` could pass a bundle rewritten as a whole | the README pins the manifest hash and the audit head; receipts must cite the audit head | `verify --tamper-demo` |
| Unsalted email hashes, and the token passed in argv | keyed HMAC for every published PII hash; the push credential goes through the environment and is scrubbed from errors | `config.pii_hash`, `pr.py` |
