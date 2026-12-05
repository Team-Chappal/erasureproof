# 00 - Judging Map

**Document ID:** EP-JDG-018
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Project Lead
**Reviewers:** QA Lead, Tech Lead
**Version date:** 2026-12-05

---

## 1. Purpose

Judges compare very different projects, so every point must be visible in an artifact, not implied by prose. This document maps each scored requirement to the artifact that satisfies it and states the current status honestly. It is the one-page answer to "where is the evidence for that?"

Status values: `built` (exists and runs), `drafted` (documented, not implemented), `target` (to be measured).

**Caveat on weights.** The official brief states requirements but publishes no point weights. The block weights in section 3 are our internal hypothesis, assembled from the brief's language and generic agent-hackathon rubrics (`research/council-v6/SCORING.md`). They are a planning tool, not an official rubric. The mandatory checklist in section 2 is the part that is non-negotiable.

**The one-line fit.** The brief asks for a real engineering job done end to end, with tools, self-checking, and safety. ErasureProof is a ticket-to-PR pipeline whose ticket is a deletion request and whose guardrail checks every tool call before it runs. Both are named ideas in the brief's own Track 2 list, fused into one loop.

---

## 2. Event requirements (Track 2)

| # | Requirement | Artifact | Where | Status |
|---|---|---|---|---|
| T-01 | Real repository of 50,000+ lines | `django-oscar` at commit `9d1f73c`, 61,638 Python lines | `.repos/django-oscar`, manifest | built (present) |
| T-02 | Running system | Oscar on local SQLite, `uv run ep app up` | `11-operations-runbook.md` | drafted |
| T-03 | SIE used meaningfully | seven roles across four SIE primitives (extract, encode, score, generate), ablation | `05-sie-integration.md`, `17-evaluation-protocol.md` | drafted |
| T-04 | Actions through tools | twelve typed MCP tools | `12-interface-spec.md` | drafted |
| T-05 | Checks its own work | rescan + tests + fingerprints, never model self-report | `08-test-and-acceptance.md`, `09-observability-proof.md` | drafted |
| T-06 | Allowlist and approvals | tool allowlist, `request_approval`, token mode | `07-security-privacy.md` | drafted |
| T-07 | Destructive actions blocked | deny rules, kill switch, dry-run default | `07-security-privacy.md` | drafted |
| T-08 | Audit log | hash-chained ledger | `09-observability-proof.md` | drafted |
| T-09 | Three real cases, each end to end | Alice; Bob after a recorded confirmation; Carol outside the hold (+ Dave and Bob B as controls) | `13-demo-script.md` | drafted |
| T-10 | One measured with/without-SIE number | `ablation/compare.json` from a frozen gold set | `17-evaluation-protocol.md` | target |
| T-11 | One blocked action or honest uncertainty | Bob refusal; S6 `not_verified` | `13-demo-script.md` | drafted |
| T-12 | Measured number is legible and recomputed | occurrence recall 41% → 100%, baseline repair 3 vs SIE 0, plus tokens; `score.py` | `17-evaluation-protocol.md` | target |
| T-13 | Real runtime reproduction, not seeded rows | a real guest order over HTTP makes the app's own logger write the email at `communication/utils.py:133` | `16-build-guide.md` | drafted |
| T-14 | A destructive action is actually blocked | `DELETE` without `WHERE`, `git reset --hard`, and a path escape are denied and logged | `07-security-privacy.md`, test A-10 | drafted |
| T-15 | MCP interoperability | the same tool server serves an external MCP client, not only the internal loop | `12-interface-spec.md` | drafted |
| T-16 | Idempotent second run | a repeated request reports "already absent" and writes nothing | `08-test-and-acceptance.md` | drafted |

---

## 3. Scored blocks

### 3.1 Fit to Track 2 (25)

| Sub-criterion | Evidence | Status |
|---|---|---|
| Real 61k-line repo, not a toy | pinned Oscar commit, line count in manifest | repo present |
| End-to-end engineering job | survivor -> code line -> patch -> test -> PR -> receipt | drafted |
| SIE is load-bearing | ablation protocol with a real baseline | target |
| Tools, not chat | typed tool contracts, Investigator cannot answer without tools | drafted |
| Self-verification | independent Verifier, offline `verify` | drafted |
| Safety | allowlist, approval, block, audit | drafted |

**Risk:** privacy framing can read as Track 1. The mitigation is that the artifact is a diff and a test suite, not a report. Every demo beat ends in changed code.

### 3.2 Autonomy (20)

| Sub-criterion | Evidence | Status |
|---|---|---|
| Planner chooses stores and hypotheses | `list_stores` output drives the plan; no constant list | drafted |
| Investigator cannot short-circuit | tools-only role, no structured output | drafted |
| Handles ambiguity | Bob confidence 0.62, stops and asks | drafted |
| Knows when to stop | budget, zero survivors, or explicit `needs_input` | drafted |
| Recovery | revert on failed patch, max attempts, retry with backoff | drafted |

### 3.3 Reliability (15)

| Sub-criterion | Evidence | Status |
|---|---|---|
| Bad input | malformed fixture and hostile note tests | drafted |
| Failed tool | adapter error surfaces as partial result, not silent success | drafted |
| Unreachable store | S6 `not_verified`, excluded from the denominator | drafted |
| Fail-closed guard | guard error blocks the action | drafted |
| Idempotency | fixture and repair are re-runnable | drafted |

### 3.4 Engineering (15)

| Sub-criterion | Evidence | Status |
|---|---|---|
| Config-driven models | `config.yaml` role map, no model ID in code | drafted |
| Typed schemas | receipt, tool I/O, adapter protocol | drafted |
| Tests | unit, contract, integration, mutation | drafted |
| Reproducibility | `verified-run/manifest.json`, `score.py`, offline `verify` | drafted |
| Code quality | ruff, mypy, small modules, no dead code | drafted |

### 3.5 Innovation (10)

| Sub-criterion | Evidence | Status |
|---|---|---|
| New loop | runtime survivor -> code line -> patch -> regression test -> receipt | drafted |
| No direct incumbent | enterprise DSAR finds data, does not patch the app | `01-business-case.md` | drafted |
| Mutation proof | `ep mutate` reintroduces the bug and requires the test to fail | `08-test-and-acceptance.md` | drafted |

### 3.6 Demo (10)

| Sub-criterion | Evidence | Status |
|---|---|---|
| Three cases end to end | Alice live; Bob and Carol as saved full runs with live judgement moments; all three recomputed by `verify` | `13-demo-script.md` | drafted |
| Shows the check | rescan and test output on screen | `13-demo-script.md` | drafted |
| One number | ablation table | `17-evaluation-protocol.md` | target |
| One refusal | Bob | `13-demo-script.md` | drafted |
| One uncertainty | S6 local ZIP plus S6b remote 403 | `13-demo-script.md` | drafted |
| Surprise | `warehouse_export.json` discovered at run time | `13-demo-script.md` | drafted |

### 3.7 Bonus (5)

| Sub-criterion | Evidence | Status |
|---|---|---|
| Guardrails | guard model plus policy deny rules | drafted |
| Kill switch | `EP_KILL=1` and `uv run ep stop` | drafted |
| Audit trail | hash-chained ledger, tamper detection | drafted |
| Monitoring | per-stage latency and cost ledger | drafted |

### 3.8 What a judge will remember

A judge watches many projects in one day. Five moments decide the memory:

1. **The live leak.** A real order over HTTP makes the app's own confirmation logger write Alice's email at `communication/utils.py:133`. Not a seeded row. Then deletion leaves it there.
2. **The trace.** A survivor becomes `src/oscar/apps/communication/utils.py:133` on screen.
3. **The recovery.** The first patch fails the suite, the agent reverts, and the second patch is narrower and green.
4. **The gate.** A human approves a diff hash; a `DELETE` without `WHERE` is refused and logged.
5. **The proof.** `uv run ep verify` recomputes 4 → 0 from store fingerprints, offline, and fails when the audit log is edited.

Everything else is supporting evidence. If the build runs short, protect these five.

---

## 4. The honesty rule

A box is ticked only when the artifact exists and runs. "Drafted" is not "done." The claims register ([`15-claims-register.md`](15-claims-register.md)) is the authority on what may be said in public. If this map and the claims register disagree, the claims register wins.

The submission must never present a `drafted` artifact as `built`, or a `target` number as `measured`. A judge who finds one inflated claim discounts every other claim.
