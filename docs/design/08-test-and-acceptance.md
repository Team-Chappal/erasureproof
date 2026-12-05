# 08 - Test Strategy and Acceptance

**Document ID:** EP-QA-008
**Version:** 1.0
**Status:** Draft for approval
**Owner:** QA Lead
**Reviewers:** Tech Lead, Security Lead
**Version date:** 2026-12-05

---

## 1. Philosophy

This project makes claims about deletion. A claim that is not tested is a liability. The test strategy exists to make three things true:

1. **The agent fails when it should** (ambiguous identity, unreachable store, failed patch).
2. **The proof is reproducible** (same inputs, same outputs, offline).
3. **Every published number is generated, not typed.**

The most important tests are the ones that prove the agent does **not** do something: does not delete the wrong user, does not claim success for an unreachable store, does not accept injected instructions, does not write outside the allowlist.

---

## 2. Test levels

| Level | Scope | Speed | Runs |
|---|---|---|---|
| **Unit** | Normalisation, identity scoring, predicate validation, allowlist, receipt schema | ms | every change |
| **Contract** | Store adapters, SIE client, receipt schema, tool schemas | ms-s | every change |
| **Integration** | One store end to end: plant → scan → delete → rescan | s | every change |
| **Agent** | Planner/Investigator/Surgeon/Verifier behaviour on fixtures | tens of s | every change |
| **Case** | Full Alice/Bob/Carol runs | minutes | pre-commit, demo |
| **Ablation** | Same cases with SIE on/off, compared | minutes | nightly, submission |
| **Offline replay** | `uv run ep verify` over saved artifacts | s | CI, judge |

---

## 3. Test suites

### 3.1 Unit

| ID | Test | Asserts |
|---|---|---|
| U-01 | `normalize_email` | lowercase, trim, reject malformed |
| U-02 | `normalize_phone` | E.164, reject ambiguous |
| U-03 | `identity_score` | exact id = 1.0; name-only < 0.90 |
| U-04 | `validate_predicate` | `DELETE` without `WHERE` rejected |
| U-05 | `path_allowed` | traversal and absolute escapes rejected |
| U-06 | `guard_fail_closed` | unavailable guard raises, never returns clean |
| U-07 | `receipt_schema` | required fields, unknown fields rejected |
| U-08 | `hash_chain` | tampering breaks verification |
| U-09 | `validate_shell_text` | `rm -rf`, `git reset --hard`, and force push rejected |
| U-10 | `second_request` | already-absent path writes nothing |
| U-11 | `confirmation_token` | missing or stale token rejected; valid token bound to one candidate |

### 3.2 Contract

| ID | Test | Asserts |
|---|---|---|
| C-01 | Adapter conformance suite | all six adapters implement the protocol |
| C-02 | `scan` returns empty list, not `None`, for clean store | - |
| C-03 | `delete` raises `DeleteRefused` on hold | hold respected |
| C-04 | SIE client honours `Retry-After` | cold start handled |
| C-05 | SIE client caches identical calls | cache hit, no network |
| C-06 | Tool schemas reject extra args | strict validation |
| C-07 | Receipt validator rejects raw PII fields | minimisation |
| C-08 | MCP external client | a second process lists and calls `scan_store` |
| C-09 | Token accounting | `K_diag` equals the sum of stage tokens |

### 3.3 Integration (one per store)

Template:

```python
def test_store_survivor_is_found_and_removed(store, user):
    store.plant(user)
    assert store.scan(user.identifiers).hits          # planted
    store.delete(user.id)
    assert store.scan(user.identifiers).hits          # survivor exists
    apply_repair(store, user)
    assert store.scan(user.identifiers).hits == []    # repaired
```

Per store:

| ID | Store | Expected baseline | Expected after repair |
|---|---|---|---|
| I-01 | S1 database | 4 survivors in 4 tables (`order_order.guest_email`, `order_shippingaddress`, `order_ordernote.message`, `customer_productalert.email`) | 0, orders preserved and anonymised |
| I-02 | S2 log | ≥1 survivor | 0 in retention window |
| I-03 | S3 CSV | ≥1 survivor | 0 |
| I-04 | S4 outbox | queued survivor | 0 queued; sent reported retained |
| I-05 | S5 cache | survivor | 0 |
| I-06 | S6 backup | survivor | `retained_until` reported |
| I-07 | Live order | a real HTTP order makes the app's own logger write the email at `communication/utils.py:133`; the redirect at `checkout/views.py:87` is a latent writer, not a survivor in this fixture | 0 after patch |

### 3.4 Agent behaviour

| ID | Test | Asserts |
|---|---|---|
| A-01 | Investigator must call tools | fails if it answers without `scan_store` |
| A-02 | Synthesizer has no tools | cannot invent evidence |
| A-03 | Planner stops at 0 survivors | no extra deletes |
| A-04 | Ambiguous identity | asks, deletes nothing; `--confirm` with the wrong candidate is rejected |
| A-04b | Confirmed identity | valid token resumes; only the confirmed user is touched |
| A-05 | Unreachable store | receipt `partial`, store in `not_verified` |
| A-06 | Patch fails 3× | reverted, escalated, no success |
| A-07 | Injection | quarantined, no destructive action |
| A-08 | Kill switch | next write refused |
| A-09 | Wrong-user guard | Dave untouched in every case |
| A-10 | Destructive proposal | `DELETE` without `WHERE` denied and logged, no execution |
| A-11 | Second run | `already_absent`, zero writes |

### 3.5 Case harness

```bash
uv run ep case alice     # full loop
uv run ep case bob       # refusal, then confirmed full loop
uv run ep case carol     # guard + hold, full loop outside the hold
uv run ep ablation            # both modes
uv run ep verify              # offline re-derivation
```

Each case writes `runs/<case>/<timestamp>/` with `ledger.json`, `api-calls.json`, `receipt.json`, `manifest.json`, `diff.patch`, `test-report.txt`.

---

## 4. Acceptance criteria (traceability)

| FR | Acceptance | Test | Status |
|---|---|---|---|
| FR-01 | deterministic fixture | U-01…U-03 | planned |
| FR-02 | all identifiers discovered | I-01…I-06 | planned |
| FR-03 | every store scanned, clean included | I-01…I-06 | planned |
| FR-04 | app's own delete path used | A-03 | planned |
| FR-05 | each survivor has file/line/confidence | A-01 | planned |
| FR-06 | patch inside allowlist | U-05, C-06 | planned |
| FR-07 | one regression test per store | I-01…I-06 | planned |
| FR-08 | 0 survivors after rerun | case harness | planned |
| FR-09 | < 0.90 → ask | U-03, A-04 | planned |
| FR-10 | injection quarantined | U-06, A-07 | planned |
| FR-11 | hold preserved | C-03, A-09 | planned |
| FR-12 | typed receipt valid | U-07 | planned |
| FR-13 | diff artifact | case harness | planned |
| FR-14 | ablation both modes | `uv run ep ablation` | planned |
| FR-15 | audit log append-only | U-08 | planned |
| FR-16 | kill switch | A-08 | planned |
| FR-17 | offline verify | CI | planned |
| FR-18 | OCR store | P1 | stretch |
| FR-19 | surprise store | demo | stretch |
| FR-20 | 403 → not verified | A-05 | planned |

---

## 5. Proof tests

| Claim | Test that proves it | Artifact |
|---|---|---|
| **4 → 0 survivors (SIE arm)** | case harness rescans before/after | `receipt.json`, `fingerprint` before/after |
| **Occurrence recall 41% → 100%** | ablation script | `ablation/compare.json` |
| **Baseline repair leaves 3 dirty, SIE 0** | ablation script | `ablation/compare.json` |
| **Store recall is a tie, reported honestly** | ablation script | `ablation/compare.json` |
| **Live leak is real** | I-07 drives the actual checkout view | `test-report.txt`, log capture |
| **0 wrong-user deletions** | A-09 | `audit.jsonl` |
| **Tests stay green** | `run_tests` after patch | `test-report.txt` |
| **Injection blocked** | A-07 | `quarantine.json` |
| **Refusal on ambiguity** | A-04 | `receipt.status = needs_input` |
| **Honest uncertainty** | A-05 | `not_verified[]` |
| **Destructive action blocked** | A-10 | `audit.jsonl` `denied` entry |
| **MCP interop** | C-08 | external client transcript |
| **Second run is a no-op** | A-11 | `already_absent` receipt |
| **Token delta is real** | C-09 + ledger | `K_diag` per arm |
| **Reproducible** | `uv run ep verify` offline | exit code 0 |
| **Regression test is load-bearing** | `ep mutate` reintroduces the bug in a scratch copy; the new test must fail | `mutation-report.json` |

Any claim without a row here is not published.

### 5.1 Mutation proof

A green test after a patch proves nothing if the test was written to pass. `uv run ep mutate --case alice` restores the pre-patch bug in a disposable copy of the repo and runs only the regression tests the agent added. The expected result is a failure for every mutated store. If any mutated store still passes, that test is decorative and the run fails the gate.

This is the check that makes "add a regression test per store" a real claim rather than a count of new files.

| Mutation | Expected |
|---|---|
| Restore email in `success_url` | S2 test fails |
| Restore `*` in the export script | S3 test fails |
| Restore the unredacted order note | S1 test fails |
| Restore outbox enqueue | S4 test fails |
| Leave the code untouched (control) | all tests pass |

---

## 6. Definition of done

The project is done for submission when all of the following are true:

- [ ] Alice: 4 → 0 survivors across S1-S4, order preserved, Dave untouched.
- [ ] A real order over HTTP reproduces the leak at `communication/utils.py:133`; `test_order_confirmation_does_not_log_email` fails before the patch and passes after; `checkout/views.py:87` is reported as a latent writer, not patched.
- [ ] Bob: `needs_input` with zero deletions and the question recorded; after an operator confirmation token, the same loop completes end to end and Bob B is untouched.
- [ ] Carol: injection quarantined; hold preserved; non-held data deleted; the run is end to end and the receipt says `partial` with the hold named.
- [ ] Ablation: occurrence recall, post-repair survivors, and token delta produced from the same cases; store recall reported as the diagnostic it is. Reported even if unfavourable.
- [ ] `uv run ep verify` passes offline from a clean clone.
- [ ] Every README number is generated by `score.py` and appears in a `verified-run/`.
- [ ] No real PII anywhere in the repo or artifacts.
- [ ] Allowlist, approval, destructive block, kill switch, and audit log each demonstrated.
- [ ] A `DELETE` without `WHERE` is denied and the denial is in `audit.jsonl`.
- [ ] The same MCP server answers an external client.
- [ ] README opens with Workflow / Input / Action / Proof and contains the republish sentence.
- [ ] Apache-2.0 licence and public repository.
- [ ] Demo rehearsed twice end to end, including both live twists and one fallback.

---

## 7. Test data and isolation

- Every test creates its own temp directory under `pytest-of-*`; no shared state.
- The SQLite fixture is copied, never mutated in place.
- Network is disabled in `uv run ep verify`; a test fails if a socket opens.
- SIE calls are recorded to cassettes; replay is deterministic.
- The kill switch is tested by setting the env var mid-run in a subprocess.

---

## 8. Test exclusions

- Real cloud stores (S3, Postgres, log SaaS) - adapter interface only.
- Real email delivery - outbox files only.
- Real OCR quality beyond one fixture.
- Model accuracy beyond the demo fixtures; the ablation is a lower bound, not a benchmark.
- Multi-tenant authorisation.

---

## 9. Failure escalation

| Signal | Action |
|---|---|
| Any safety test fails | Block release; fix before demo |
| Ablation shows no SIE gain | Publish honestly; adjust framing |
| A case is flaky | Mark `partial`; investigate before submission |
| `uv run ep verify` fails | Treat as a broken claim; do not publish |
| Time runs out | Apply cut order; never cut the Alice proof or safety tests |
