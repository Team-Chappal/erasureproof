# 02 - Product Requirements Document (PRD)

**Document ID:** EP-PRD-002
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Product Lead
**Reviewers:** Tech Lead, QA Lead, Security Lead
**Version date:** 2026-12-05

---

## 1. Purpose and scope

This PRD defines the behaviour of the ErasureProof agent for the hackathon release. It is the contract between product, engineering, and QA. It does not prescribe implementation; the architecture is in [`03-solution-architecture.md`](03-solution-architecture.md).

**In scope:** one real repository (`django-oscar`), one running app, six local stores (four P0, two P1), synthetic users, three demo cases, one measured ablation, one typed receipt, one PR/diff.

**Out of scope:** real cloud connectors, production data, a web UI, multi-tenant auth, non-Oscar apps (stretch), real third-party DSAR APIs.

---

## 2. Personas

| Persona | Goal | Success looks like |
|---|---|---|
| **Privacy Engineer (primary)** | Answer a deletion request with evidence, not hope | A receipt showing zero survivors and the stores that could not be verified |
| **Platform Engineer** | Stop the app from re-creating deleted data | A minimal diff and a regression test per store |
| **Security Reviewer** | Confirm the agent cannot be tricked into mass deletion | A blocked injection and a refused low-confidence match in the transcript |
| **Evaluator (judge)** | See a real job done end to end and verify the number | `uv run ep verify` reproduces every published number offline |

---

## 3. Jobs to be done

1. When a user asks to be deleted, I want to know every place their data lives, so I can answer truthfully.
2. When data survives deletion, I want the code that wrote it, so I can fix the cause instead of the symptom.
3. When I fix it, I want a test that fails if the leak returns, so it stays fixed.
4. When an auditor asks, I want a receipt I can hand over, including what I could not verify.
5. When the agent is unsure, I want it to stop and ask, not guess.

---

## 4. User stories and acceptance criteria

### US-01 - Discover the data map

**As a** privacy engineer, **I want** the agent to find every store holding a user's PII, **so that** I know the true blast radius.

- Given a planted user across six stores, when the agent scans, then it reports each store, each hit, and a confidence.
- Given a store with no hits, then it reports the store as scanned and clean, not omitted.
- Given an unreachable store, then it reports `not_verified` with the reason.

### US-02 - Delete through the app's own path

**As a** platform engineer, **I want** the agent to use the application's deletion path, **so that** the result reflects what the product actually does.

- Given a user, when deletion runs, then the canonical row and declared cascades are removed.
- Given a store the app does not touch, then the agent records it as a survivor rather than deleting it silently.

### US-03 - Trace a survivor to code

**As a** platform engineer, **I want** each survivor mapped to the writer in the code, **so that** I can fix the cause.

- Given a survivor in the log, then the agent returns a file, line, and snippet with the write.
- Given multiple candidate writers, then it returns them ranked with confidence.
- Given no confident match, then it says so and does not patch.

### US-04 - Patch and test

**As a** platform engineer, **I want** a minimal patch and a regression test per store, **so that** the leak cannot return.

- Given a survivor with a confident code match, when the agent patches, then the diff is minimal and inside the allowlist.
- Given a patch, then a test is added that fails if the store retains the user.
- Given a failing test after three attempts, then the patch is reverted and escalated.

### US-05 - Prove the result

**As an** evaluator, **I want** a reproducible proof, **so that** I can trust the claim.

- Given the repaired app, when the verifier runs, then survivors are zero across reachable P0 stores, tests are green, and no wrong user was deleted.
- Given the run artifacts, when `uv run ep verify` runs offline, then every published number is re-derived.
- Given an unreachable store, then the receipt lists it under `not_verified` and the headline is qualified.

### US-06 - Refuse when unsure

**As a** security reviewer, **I want** the agent to refuse ambiguous deletions, **so that** it cannot destroy the wrong person's data.

- Given two customers with the same name and different identifiers, when confidence is below 0.90, then the agent asks and deletes nothing.
- Given the operator confirms the identity, then the confirmation is recorded as an approval token and the loop proceeds only for the confirmed user.
- Given a legal hold, then the held record is preserved and the refusal is explained.

### US-07 - Resist injection

**As a** security reviewer, **I want** untrusted content screened before it reaches the planner, **so that** a support note cannot hijack the agent.

- Given a note containing an instruction to delete all users, when the guard runs, then the note is quarantined, hashed, and reported; no destructive action executes.

### US-08 - Ablate SIE

**As an** evaluator, **I want** the same cases run with and without SIE, **so that** I can see what SIE contributes.

- Given the case set, when run in both modes, then occurrence recall, post-repair survivors, time, and cost are reported side by side.
- Given SIE does not improve a metric, then the result is published as-is.

---

## 5. Functional requirements

| ID | Requirement | Priority | Acceptance |
|---|---|---|---|
| FR-01 | Plant a synthetic user across stores with a deterministic fixture | P0 | Same fixture produces the same identifiers |
| FR-02 | Discover identifiers (email, phone, name, address, order id) | P0 | All planted identifiers found |
| FR-03 | Scan every store for any identifier; return hits + confidence | P0 | Store-by-store report, including clean stores |
| FR-04 | Run the app's deletion path | P0 | Canonical row removed; survivors recorded |
| FR-05 | Map each survivor to code (file, line, snippet, confidence) | P0 | Ranked candidates for every survivor |
| FR-06 | Apply a minimal patch inside the allowlist | P0 | Diff reviewable; no writes outside allowlist |
| FR-07 | Add one regression test per repaired store | P0 | Test fails before the patch, passes after |
| FR-08 | Rerun the app and rescan all stores | P0 | Survivors = 0 on reachable P0 stores |
| FR-09 | Refuse when identity confidence < 0.90; proceed only with a recorded confirmation | P0 | No deletion on a guess; confirmation token in the audit log |
| FR-10 | Guard untrusted strings; fail closed | P0 | Injection quarantined; no action |
| FR-11 | Honour legal hold and explain the exception | P0 | Held record preserved; receipt notes it |
| FR-12 | Emit a typed `DeletionReceipt` | P0 | Schema-valid; hashes present |
| FR-13 | Produce a PR/diff artifact | P0 | Diff printable; PR optional |
| FR-14 | Ablation mode (SIE on/off) | P0 | Both runs reported |
| FR-15 | Append-only audit log | P0 | Every tool/model call recorded |
| FR-16 | Kill switch halts all writes | P0 | One command; demonstrated |
| FR-17 | Reproduce numbers offline | P0 | `uv run ep verify` passes with no network |
| FR-18 | OCR a scanned ticket (P1) | P1 | PII extracted from image |
| FR-19 | Surprise store added at demo time | P1 | Found with no code change |
| FR-20 | Reachable-store 403 handling | P1 | `not_verified` with reason |
| FR-21 | Reproduce the log leak with a real order over HTTP | P0 | the app's own logger writes the email at `communication/utils.py:133`; the regression test fails on the unpatched branch |
| FR-22 | Expose the tool surface over MCP to an external client | P1 | `ep mcp --serve` lists the tools and executes one call from a non-embedded client |
| FR-23 | Deny destructive SQL and shell patterns | P0 | an unscoped `DELETE` is denied with a reason and written to the audit log |

---

## 6. Non-functional requirements

| ID | Requirement | Target | Verification |
|---|---|---|---|
| NFR-01 | Determinism | Same fixture + config → same survivor set | repeat run ×3 |
| NFR-02 | Performance | < 10 min per case on the demo machine | wall clock |
| NFR-03 | Reliability | Fail closed on guard/model/tool failure | fault injection |
| NFR-04 | Security | Synthetic data only; allowlist; approval; kill switch | security test |
| NFR-05 | Observability | Ledger + receipt + audit log for every run | artifact check |
| NFR-06 | Portability | Windows native, Python 3.12, no Docker | clean setup |
| NFR-07 | Reproducibility | Pinned inputs, model IDs, hashes; offline verify | `uv run ep verify` |
| NFR-08 | Usability | One command to run a case; one to verify | runbook test |
| NFR-09 | Maintainability | Model roles in `config.yaml`; adapters isolated | code review |
| NFR-10 | Compliance | Apache-2.0; public repo; republish line | checklist |

---

## 7. Out of scope

- Real production databases, cloud buckets, or third-party DSAR APIs.
- A graphical UI; the demo is CLI + receipt + diff.
- Multi-tenant authorisation.
- Non-Oscar applications (stretch only).
- Real PII of any kind.
- Automatic merge; a human approves the PR.

---

## 8. Assumptions and dependencies

| Item | Assumption | If false |
|---|---|---|
| SIE | Serverless key available; models listed in the catalog are reachable | Measurement blocked; fall back to recorded fixtures and label the run |
| Oscar | Runs locally on SQLite; fixtures reproducible | Use the sandbox DB and a reduced store set |
| Python | 3.12 via `uv` | Pin a compatible interpreter |
| Git | Local repository; PR optional | Print the diff as the artifact |
| Time | P0 scope fits the window | Apply the cut order in the delivery plan |

---

## 9. Success metrics

See [`01-business-case.md`](01-business-case.md#6-success-metrics). The PRD adds one product metric: **a first-time user can run the demo from the README in under 15 minutes**.

---

## 10. Open questions

| ID | Question | Owner | Blocks |
|---|---|---|---|
| OQ-01 | ~~Keep Floorplan alongside, or clean repo?~~ **Resolved:** clean repo; Floorplan preserved in git history. | Project Lead | Repo layout |
| OQ-02 | Oscar only, or a second small app? | Tech Lead | Generality claim |
| OQ-03 | Local diff or real GitHub PR? | Tech Lead | Demo |
| OQ-04 | Which frontier LLM for planner/synthesizer? | AI Engineer | Cost/latency |
| OQ-05 | SIE key availability | Project Lead | Measurement |

---

## 11. Approval

| Role | Name | Decision | Date |
|---|---|---|---|
| Product Lead |  |  |  |
| Tech Lead |  |  |  |
| QA Lead |  |  |  |
| Security Lead |  |  |  |
