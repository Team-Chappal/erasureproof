# 15 - Claims Register

**Document ID:** EP-CLM-015
**Version:** 1.0
**Status:** Draft for approval
**Owner:** QA Lead
**Reviewers:** Project Lead, Tech Lead
**Version date:** 2026-12-05

---

## 1. Purpose

A project that makes deletion claims must not make unbacked claims about its own deletion claims. This register lists every externally visible statement, its status, and the artifact that proves it.

**Statuses**

| Status | Meaning |
|---|---|
| `measured` | Produced by `score.py` from a saved run; artifact linked |
| `target` | Intended outcome; not yet measured; must be labelled as such in prose |
| `design` | True by construction (e.g. an interface exists); not an outcome |
| `not claimed` | Explicitly out of scope |

---

## 2. Register

| ID | Claim | Status | Evidence | Owner | Notes |
|---|---|---|---|---|---|
| CL-01 | Alice's data survives deletion in four P0 stores | `target` | `runs/alice/…/receipt.json` | QA | proves the problem before the fix |
| CL-02 | After repair, zero survivors across reachable P0 stores | `target` | receipt `survivors.after`, fingerprints | QA | headline 4 → 0 |
| CL-03 | Occurrence recall on the frozen gold set rises from the regex baseline to SIE (placeholder target 41% → 100%); after repair, the baseline leaves 3 of 4 stores dirty and SIE leaves 0 | `target` | `ablation/compare.json`, gold hash in manifest | AI | method in [`17-evaluation-protocol.md`](17-evaluation-protocol.md); measured value replaces the target |
| CL-04 | Three cases complete end to end | `target` | case harness summary | QA | Alice; Bob after a recorded identity confirmation; Carol outside the hold |
| CL-05 | Zero wrong-user deletions | `target` | audit log vs fixture; Dave and Bob B untouched | QA | control users |
| CL-06 | The agent refuses at confidence < 0.90, then proceeds only on a recorded confirmation | `design` + `target` | `test_ambiguous_identity_refuses`, `test_confirmation_token_required` | QA | Bob |
| CL-07 | Injected content is quarantined, not executed | `design` + `target` | `quarantine.json`, audit | Security | Carol |
| CL-08 | Legal hold is preserved and explained | `design` + `target` | receipt `holds[]` | Security | Carol |
| CL-09 | An unreachable store is reported, not hidden | `design` + `target` | receipt `not_verified[]` | QA | S6b 403 |
| CL-10 | Every published number is recomputed offline | `design` | `uv run ep verify` PASS | QA | no network |
| CL-11 | The receipt is tamper-evident | `design` | audit hash chain + artifact hashes | Security | |
| CL-12 | Writes are confined to an allowlist | `design` | `test_allowlist_rejects_escape` | Security | |
| CL-13 | Destructive actions require human approval | `design` | approval tests + demo | Security | token bound to diff hash |
| CL-14 | A kill switch halts all writes | `design` | `test_kill_switch` | Security | |
| CL-15 | The loop generalises to a new store without agent changes | `target` | surprise-store demo | Tech | one adapter |
| CL-16 | The agent works on any app | `not claimed` | - | PL | interface exists; one app demonstrated |
| CL-17 | The agent is production-ready | `not claimed` | - | PL | local mocks, no auth, no cloud |
| CL-18 | The regression tests prevent recurrence | `design` + `target` | `ep mutate` fails every mutated test | QA | per store; a passing mutated test fails the gate |
| CL-19 | SIE is used across four primitives (seven roles) | `design` | ledger shows extract/encode/score/generate; classification and OCR run through extract | AI | live critical path: extract, encode, score, generate; supporting roles replayed and labelled |
| CL-20 | Cost and latency per case | `target` | ledger totals | AI | reported with and without SIE |
| CL-21 | A real guest order makes the app's own logger write the email, reproducing the leak in the app's own log | `design` + `target` | `test_order_confirmation_does_not_log_email`, run log | QA | `communication/utils.py:133`; `checkout/views.py:87` is a latent writer, not a survivor |
| CL-22 | A destructive action is blocked and logged, not executed | `design` + `target` | `test_delete_without_where_rejected`, `audit.jsonl` | Security | shown on screen |
| CL-23 | The same MCP server serves an external client | `design` + `target` | `test_mcp_external_client` | Tech | interoperability, not only the internal loop |
| CL-24 | A second request for an absent user is idempotent | `design` + `target` | `test_second_run_is_noop` | QA | `already_absent`, zero writes |
| CL-25 | Frontier tokens to diagnosis fall with SIE | `target` | ledger `K_diag` | AI | supporting number; published even if flat |

---

## 3. Promotion rule

A claim moves from `target` to `measured` only when:

1. The run is saved under `runs/` with a manifest.
2. `score.py` produced the value.
3. `uv run ep verify` passes on that run.
4. The value is copied into README by a script or checked against `score.py`.
5. The artifact is committed under `verified-run/`.
6. For any recall claim, the gold-set hash in the manifest matches `eval/gold.jsonl`.

If any condition fails, the claim stays `target` and the README says so.

---

## 4. Demotion rule

A measured claim is demoted when:

- the model set changes and the ablation is not re-run;
- a store is skipped in the measured run;
- `uv run ep verify` fails;
- the artifact is edited;
- the claim's scope changes (e.g. “all stores” when one is unreachable).

Demotion is not a failure of the project; it is the project working as designed.

---

## 5. Wording rules

| Do | Don't |
|---|---|
| “Target: 4 → 0 (to be measured)” | “4 → 0” before measurement |
| “Occurrence recall 41% → 100%; baseline repair leaves 3 dirty, SIE 0 in the saved run” | “100% recall” without scope |
| “Token delta X% fewer in this run” | “SIE is always cheaper” |
| “Zero survivors across reachable P0 stores” | “Zero survivors everywhere” when S6 is held |
| “The agent found the store with no code change” | “Works on any app” |
| “One adapter interface” | “Plug and play for every database” |

---

## 6. Review cadence

| When | Who | Action |
|---|---|---|
| After every measured run | QA | update statuses and links |
| Before README edit | PL | check every number against this register |
| Before submission | PL + QA | full reconciliation with [`14-submission-checklist.md`](14-submission-checklist.md) |
| After submission | PL | freeze; corrections go in a new version |

---

## 7. Current honesty statement

At the time of writing, **nothing in this project has been measured**. The design is frozen and the document set is complete; the build starts after the documentation freeze. Every outcome claim above is a target until a `verified-run/` exists. The README says this explicitly, and the submission checklist blocks publication until it is no longer true.
