# Built vs design

The documents in this folder are the pre-build design set (frozen 2026-12-05, before any code existed).
The build followed them, and changed course where measurement or the real codebase said otherwise.
Where a document here and the code disagree, the code and the top-level [README](../../README.md) are current.

| Design said | Built | Why |
|---|---|---|
| `fastino/gliner2-privacy-filter-PII-multi` for PII | `superlinked/pii-redact` | the privacy-filter model is not on SIE Serverless (`GET /v1/models`, 2026-12-05); pii-redact found street addresses that GLiNER2-large missed on our probe |
| `Qwen/Qwen3Guard-Gen-0.6B` guard | `Qwen/Qwen3Guard-Gen-4B` for input and output | 0.6B is not on Serverless; GLiGuard-300M was tried for input and flagged benign deletion requests, Qwen3Guard flagged only the injected paragraph |
| `knowledgator/gliclass-large-v3.0` | `knowledgator/gliclass-instruct-large-v1.0` (configured, not on the critical path) | v3.0 not on Serverless |
| PaddleOCR store | dropped | first item in the design's own cut order; no image store in the live shop |
| Alice checks out as a guest | Alice is a registered customer | a guest order is not linked to the account, so leaving it behind is correct Django behaviour, not a bug |
| "purge the export job", "patch per survivor" | two kinds of repair: code fixes (with regression tests) for what the app writes or keeps; data remediation for existing copies | only the log line and the deletion path are code defects; exports, outbox and backups are copies |
| Orders deleted for Alice, held for Carol | orders are never deleted: personal fields are anonymised; Carol's order is under a litigation hold and kept intact | one consistent retention rule |
| Seeded fixture rows | every record is written by Oscar itself over HTTP (sign-up, checkout, staff notes, CSV download) | the leak must be the app's, not ours |
| Deterministic patch recipes | the surgeon is an LLM working test-first through tools; the verifier is code | no answers are hardcoded; an unfixed root cause is reported as `unresolved` |
| `uv run ep ...` | `python -m erasureproof ...` | the machine's application-control policy blocks generated `.exe` shims |
| 41% -> 100% recall target | whatever `score.py` measures | targets are not results; see `verified-run/numbers.json` |
