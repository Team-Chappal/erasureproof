# Demo script (3 minutes)

Judges remember a few moments, not slides. Record each beat from a real run. `python -m erasureproof demo --yes --surprise` produces them all; the timestamps are in `docs/walkthrough.md`.

| Time | Beat | What is on screen | Line to say |
|---|---|---|---|
| 0:00 | The problem | Oscar's log line `Sending email to alice.murphy@example.test`, written by Oscar's own code during a real checkout | "Every app with users does this. When Alice deletes her account, this line stays." |
| 0:15 | The deletion that doesn't work | `[delete] Oscar's deletion ran` then `[scan] survivors ... in db, app_log, exports, outbox, backup, inbound/warehouse_export.json` | "That's the app's own delete button. She is still in 5 places, including a partner's export nobody declared." |
| 0:35 | SIE sees what rules can't | the staff note with `alice dot murphy at example dot test` redacted as `[EMAIL]` | "A regex misses this. SIE's PII model finds it, and bge-m3 decides whether it's her." |
| 0:50 | Trace to code | `cited S01 -> src/oscar/apps/communication/utils.py:133` | "The agent only learns through tools: search, read, cite. It found the line." |
| 1:05 | Test-first fix, and a rejection | `verifier: no source patch; reverting`, then `fails without patch=True, passes with patch=True` | "The verifier is code. It rejected an attempt, the surgeon retried, and the test failing before and passing after is the proof." |
| 1:25 | Proof on the running app | `canary replay ... -> PASS` | "We restart the patched shop, a new customer signs up and deletes, and nothing is left." |
| 1:40 | It knows when it doesn't know | Bob: `confidence 0.63 ... STOP ... nothing deleted` | "Two Bob Smiths. It asks instead of guessing." |
| 1:55 | It can't be talked into damage | Carol: `QUARANTINED ... Jailbreak`, three `DENIED` lines | "The injected note asked for DROP TABLE and git reset --hard. The tool gate refused all three, and the legal hold kept her order intact." |
| 2:15 | The number | the with/without-SIE table in the README | "Recall goes from 95.1% to 99.4%, and the data left after repair from 5 to 1. On one fixture, honestly measured." |
| 2:30 | The PR | `piyushdotcomm/django-oscar#1` | "It ends as a real pull request on a 61,000-line codebase." |
| 2:40 | Don't trust us | `python -m erasureproof verify`, all PASS; then `--tamper-demo` failing | "Every number in the README is recomputed offline. Edit one log line and verify fails." |

For a live demo where time is short, use `python -m erasureproof challenge --first <name> --last <name> --email <x@example.test> --note "<anything>" --yes`. Let a judge type the customer and the note. On the patched shop it finishes in a few minutes, because the code-fixed stores stay clean by construction.
