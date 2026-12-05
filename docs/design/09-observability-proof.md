# 09 - Observability and Proof

**Document ID:** EP-OBS-009
**Version:** 1.0
**Status:** Draft for approval
**Owner:** AI Engineer
**Reviewers:** QA Lead, Tech Lead
**Version date:** 2026-12-05

---

## 1. Purpose

The product's claim is "this user is gone, and here is why you should believe it." That claim is only as good as the records behind it. This document defines what is recorded, how it is hashed, and how a third party re-derives every published number without network access.

**Rule:** no number appears in prose unless `score.py` produced it from a saved run.

---

## 2. Artifact map

```
runs/
  alice/
    2026-12-06T10-14-03Z/
      config.snapshot.yaml
      fixture.json
      ledger.json            # every agent/tool/model call
      api-calls.json         # native SIE calls
      audit.jsonl            # append-only, hash-chained
      quarantine.json        # guard trips
      receipt.json           # typed DeletionReceipt
      manifest.json          # hashes of everything above
      diff.patch             # the repair
      test-report.txt        # before/after suite
      store-fingerprints.json
verified-run/
  manifest.json              # frozen pointer to the submitted run
  receipt.json
  report.html                # self-contained, offline, opens in a browser
  ablation/
    compare.json
    without-sie/
    with-sie/
```

The submitted run is copied into `verified-run/` and its manifest is committed. Everything else is regenerable.

### 2.1 The HTML report

Judges should not have to run a command to see the evidence. `uv run ep report` renders `verified-run/report.html` from the frozen artifacts, with no network and no JavaScript required.

| Section | Content |
|---|---|
| Header | case, user hash, commit, timestamp, verdict |
| Store table | store, scanned, before, after, verified, fingerprint, reason |
| Ablation | baseline vs SIE: recall, precision, survivors, time, calls |
| Diff | the four patches, syntax-highlighted, with file and line |
| Tests | the added tests and the pass/fail output |
| Ledger | SIE calls by primitive and model |
| Audit | the hash chain head and the verify result |
| Limits | `not_verified`, holds, and what the run does not claim |

The report embeds the receipt JSON and the manifest hash. A reader can copy the receipt into `uv run ep verify --receipt` and get the same exit code. The report is a view; the receipt and the audit chain are the authority.

---

## 3. Ledger

One JSON object per call, appended, never edited:

```json
{
  "seq": 14,
  "ts": "2026-12-06T10:14:11.204Z",
  "stage": "investigate",
  "actor": "investigator",
  "kind": "sie",
  "name": "encode",
  "model": "BAAI/bge-m3",
  "input_hash": "sha256:…",
  "output_hash": "sha256:…",
  "latency_ms": 412,
  "tokens": 0,
  "status": "ok",
  "parent_seq": 9
}
```

| Field | Why it exists |
|---|---|
| `seq` + `parent_seq` | reconstruct the causal tree of the run |
| `actor`, `stage` | attribute work to an agent role |
| `input_hash`, `output_hash` | prove what was sent and received without storing PII |
| `latency_ms`, `tokens` | cost and performance claims |
| `status` | distinguish degraded from clean |

**No raw PII.** Free text is represented by a salted hash plus its store location.

---

## 4. Audit log

Append-only JSONL with a hash chain:

```json
{"seq":1,"prev":"genesis","event":"scan","store":"S1","args":{"ids":"h:…"},"result":"3 hits","approval":null,"hash":"…"}
{"seq":2,"prev":"…","event":"apply_patch","path":"oscar/apps/checkout/…","approval":"apr-7f2","hash":"…"}
```

Verification recomputes `hash = H(prev || canonical(event))`. Any edit, insertion, or deletion breaks the chain and fails `uv run ep verify`.

### 4.1 Audited events

| Event | Recorded |
|---|---|
| Every tool call | name, args hash, result hash, duration |
| Every model call | model, primitive, hashes, latency |
| Every write | path, diff hash, approval id |
| Every refusal | reason, predicate, confidence |
| Every guard trip | content hash, rule, action |
| Every approval | operator, timestamp, exact action |
| Kill switch | who, when, what was halted |

---

## 5. Receipt

The receipt is the human-facing proof and the machine-checkable record. Schema is frozen in [`12-interface-spec.md`](12-interface-spec.md#4-deletionreceipt). Summary:

| Section | Content |
|---|---|
| `request` | user, identifiers (hashed), scope, timestamp |
| `stores` | one entry per store: scanned, hits, deleted, retained, verified, reason |
| `survivors_before` / `after` | counts, with per-store detail |
| `repairs` | file, line, diff hash, test id, status |
| `not_verified` | store, reason, what would be needed |
| `holds` | record, policy, expiry |
| `safety` | blocked actions, quarantine, approvals |
| `measurements` | recall, survivors, time, tokens |
| `integrity` | artifact hashes, signature |

The receipt carries **locations and hashes**, never raw values.

---

## 6. Manifest and reproducibility

`manifest.json` pins everything that could change the result:

```json
{
  "run_id": "alice-2026-12-06T10-14-03Z",
  "repo": {"url": "…", "commit": "…", "dirty": false},
  "python": "3.12.x",
  "config_hash": "sha256:…",
  "fixture_hash": "sha256:…",
  "models": {"extract": "fastino/gliner2-privacy-filter-PII-multi", "embed": "BAAI/bge-m3", "…": "…"},
  "sie_endpoint": "https://api.superlinked.com",
  "artifacts": {"receipt.json": "sha256:…", "ledger.json": "sha256:…", "diff.patch": "sha256:…"},
  "wall_time_s": 412,
  "created_at": "2026-12-06T10:14:03Z"
}
```

Reproduction means: same fixture, same config, same model IDs, same artifact hashes. If a model version changes upstream, the manifest makes the discrepancy visible instead of silent.

---

## 7. `score.py`

Recomputes every published number from artifacts alone:

| Output | Source |
|---|---|
| `survivors_before`, `survivors_after` | receipt + store fingerprints |
| `recall_with_sie`, `recall_without_sie` | ablation directories |
| `wrong_user_deletions` | audit log cross-check against fixture |
| `blocked_actions` | audit + quarantine |
| `time_per_case` | ledger timestamps |
| `tokens`, `cost_estimate` | ledger totals |
| `tests_green` | test-report parser |
| `integrity_ok` | hash-chain and artifact verification |

`score.py` is deterministic and has no network access.

---

## 8. The verify command

```
1. Load verified-run/manifest.json
2. Recompute hashes of every artifact
3. Recompute audit hash chain
4. Re-run score.py
5. Compare to published numbers (receipt + README claims file)
6. Assert zero survivors where claimed
7. Assert no real PII patterns in artifacts
8. Exit non-zero on any mismatch
```

A judge runs one command and sees PASS/FAIL per claim, plus the recomputed table.

---

## 9. Operator view during a run

The demo is a CLI with a live event stream:

```
[plan]     next: S2 log - hypothesis: append-only writer
[scan]     S2  3 hits (conf 0.98)
[guard]    note  QUARANTINED  injection: instruction-override
[trace]    S2  src/oscar/apps/communication/utils.py:133  logger.info("Sending email to %s", recipient_email)
[repair]   proposed diff (12 lines) - awaiting approval
[approve]  apr-7f2 granted
[apply]    ok
[test]     new test fails before patch, passes after
[verify]   S1 0  S2 0  S3 0  S4 0  |  S6 retained_until 2027-01-10
[receipt]  status=partial  survivors 4 → 0 (reachable P0)
```

Every line maps to a ledger entry. The visible stream and the saved ledger are the same data.

---

## 10. Dashboards (CLI, not Grafana)

| View | Command | Shows |
|---|---|---|
| Live run | `uv run ep demo` | stream above |
| Store map | `uv run ep map` | per-store status, before/after |
| Ledger | `uv run ep ledger` | call tree, latency, tokens |
| Audit | `uv run ep audit` | writes, approvals, refusals |
| Ablation | `uv run ep ablation` | side-by-side metrics |
| Verify | `uv run ep verify` | claim-by-claim PASS/FAIL |

A web dashboard is explicitly out of scope; the artifacts are the interface.

---

## 11. Failure visibility

| Failure | Visible as | Never |
|---|---|---|
| Store unreachable | `not_verified[]` + reason | silently skipped |
| Guard down | run stops, `guard_unavailable` | proceeds unguarded |
| Model degraded | `degraded` flag on the step | counted as clean |
| Patch reverted | `reverted` + attempt count | reported as fixed |
| False claim | `uv run ep verify` fails | published |

---

## 12. Retention of artifacts

| Artifact | Retention | Contains PII |
|---|---|---|
| `receipt.json` | permanent (submission) | no (hashes/locations) |
| `ledger.json` | permanent | no |
| `audit.jsonl` | permanent | no |
| `diff.patch` | permanent | no |
| Raw store snapshots | deleted after run | yes (synthetic) |
| SIE cassettes | until submission | synthetic text only |

---

## 13. Judge-facing summary

If a judge reads only one thing, it should be `verified-run/receipt.json` plus the `uv run ep verify` output. The receipt says what happened per store; `uv run ep verify` proves the receipt was not edited and that the numbers still follow from the artifacts. Everything else in this document exists to make those two things true.
