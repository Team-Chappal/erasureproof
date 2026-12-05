# 01 - Business Case

**Document ID:** EP-BC-001
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Product Lead
**Reviewers:** Project Lead, Tech Lead
**Version date:** 2026-12-05

---

## 1. Executive summary

Every application that stores user data receives deletion requests. The standard response is to delete the canonical row and assume the job is done. It usually is not: the same person remains in application logs, analytics events, search indexes, caches, support exports, email systems, and backups. The application then re-creates the data on the next request.

Enterprise privacy suites can discover where data lives, and code scanners can flag sensitive fields. Neither closes the loop: neither patches the application code that keeps writing the data, neither adds a regression test, and neither proves that a specific person is actually gone.

**ErasureProof** is an agent that closes that loop. It traces a user across every store, runs the app's own deletion path, finds the survivors, traces each survivor to the line of code that wrote it, patches the code, adds a regression test per store, reruns the app, and issues a typed receipt. It ends with a pull request and a number a reviewer can reproduce.

The hackathon version targets `django-oscar`, a real ~61.6k-line e-commerce codebase, with six local stores and synthetic users. The same loop generalises to any app that can expose its stores through an adapter.

---

## 2. The problem

### 2.1 Who has it

| Role | Pain |
|---|---|
| Privacy / DPO | A deletion request is answered with a spreadsheet and trust. Auditors ask for evidence; there is none. |
| Platform engineer | Asked to "make deletion work" across services they did not write, with no map of where data goes. |
| Security reviewer | Cannot tell whether a deletion actually removed the data or only the visible record. |
| Engineering manager | Repeats the same remediation every time an audit or a customer request arrives. |

### 2.2 Difficulty drivers

- **Data is polyglot.** The same person is a row, a log line, a CSV cell, a cache blob, an email, and a backup object.
- **Deletion is distributed.** A cascade in the ORM stops at the first foreign key; it does not reach logs or exports.
- **The defect is in code.** A `logger.info(user.email)` or an export job that selects `*` recreates the leak after every manual cleanup.
- **Evidence is missing.** A report that says "deleted" is not proof. Proof is a rescan that returns zero, plus a test that fails if the data comes back.

### 2.3 Timing drivers

| Driver | Detail |
|---|---|
| **GDPR Article 17** | Right to erasure; fines and audit exposure. |
| **India DPDP Act + Rules** | Full effect from 13 May 2027; deletion and evidence obligations. |
| **CCPA / CPRA** | Consumer deletion rights with verification duties. |
| **AI-generated code** | More code paths write user data, faster, with less review. |
| **Agentic tooling** | For the first time, an agent can trace, patch, test, and prove in one loop. |

---

## 3. Market and alternatives

| Alternative | What it does | Gap |
|---|---|---|
| BigID, OneTrust, Securiti | Enterprise discovery and DSAR workflow | Does not patch the application or add regression tests; closed, expensive, integration-heavy |
| Bearer, Semgrep, GitHub secret scanning | Finds sensitive data in code | Finds, does not fix; no runtime proof |
| Django deletion helpers | Per-model delete/cascade | No cross-store discovery, no proof, no repair |
| Manual runbook | Human searches, deletes, writes a note | Slow, unrepeatable, no evidence |
| `ghostData`, `TraceProof`, `lethe`, `vismaran` | Deletion audit / AI-memory erasure (small, early projects) | Audit only; no code trace, patch, test, or PR |

**Closest product, stated plainly:** BigID or OneTrust for discovery and DSAR workflow; Semgrep or CodeQL for finding sensitive data in code. Neither closes the chain from a runtime survivor to a patched writer, a regression test, and a per-person proof. That chain is the project.

**The gap ErasureProof fills:** runtime survivor → code line → patch → regression test → verified receipt → pull request. No surveyed tool closes that chain.

---

## 4. Proposed solution

### 4.1 The job, stated concretely

> Given a repository, a running app, a user id, and a set of data stores, find every copy of that user's PII, run the app's deletion path, trace each survivor to the code that wrote it, patch the code, add a regression test per store, rerun, and prove the user is gone - or say exactly what could not be verified.

### 4.2 User outcomes

- A **data map**: every store, every hit, every confidence score.
- A **repair**: a minimal code diff plus one regression test per store.
- A **proof**: a rescan showing zero survivors, a green test run, and a typed receipt.
- A **review artifact**: a pull request a human can approve, reject, or amend.
- An **honest boundary**: the stores that could not be reached are listed, not hidden.

### 4.3 Need for an agent

A script can delete known columns. It cannot decide which store to inspect next, interpret an ambiguous identity, read a log line, find the writer in 61k lines of code, choose a patch, or recognise that a legal hold forbids deletion. Those are judgement steps that need tools, evidence, and a stop condition.

---

## 5. Value proposition

| Value | How it is realised |
|---|---|
| **Risk reduction** | Fewer surviving copies of PII after a deletion request; evidence for auditors. |
| **Engineering time** | One loop replaces manual tracing across stores and code. |
| **Prevention, not cleanup** | The regression test stops the leak from returning. |
| **Audit readiness** | Typed receipt, hashes, ledger, reproducible run. |
| **Reusable asset** | Store adapters and SIE roles generalise beyond the demo app. |

---

## 6. Success metrics

All numbers below are **targets** until a `verified-run/` bundle exists.

| ID | Metric | Target | How measured |
|---|---|---|---|
| M-01 | Survivors after repair | 4 → 0 across P0 stores | rescan count |
| M-02 | Occurrence recall and post-repair survivors, SIE vs no SIE | target 41% → 100% occurrences; baseline 3 dirty → SIE 0 dirty | occurrence and survivor counts |
| M-03 | End-to-end case pass rate | 3/3 | case harness |
| M-04 | Wrong-user deletions | 0 | identity audit |
| M-05 | Time per case | under 10 minutes | wall clock |
| M-06 | Reproducibility | `uv run ep verify` passes offline | CI/local run |
| M-07 | Safety | 1 blocked action + 1 refusal demonstrated | demo transcript |

**Anti-metrics** (what would make this a failure even if it works): a green demo that only handles one hardcoded store; a receipt that claims success for an unreachable store; a patch that passes tests by deleting the test; a number that cannot be re-derived.

---

## 7. Stakeholders and RACI

| Activity | Project Lead | Product Lead | Tech Lead | AI Engineer | QA Lead | Security Lead |
|---|---|---|---|---|---|---|
| Scope and priorities | A | R | C | I | C | C |
| Requirements | A | R | C | C | C | C |
| Architecture | A | I | R | C | C | C |
| SIE integration | I | I | A | R | C | C |
| Security and privacy | A | C | C | C | C | R |
| Test and proof | A | I | C | C | R | C |
| Demo and submission | R | C | C | C | C | C |

R = responsible, A = accountable, C = consulted, I = informed.

---

## 8. Investment and constraints

| Item | Detail |
|---|---|
| Build window | Hackathon window ending 2026-12-07 (docs frozen 2026-12-05) |
| Team | 1-4 people, roles above |
| SIE | Serverless, $20 starter credits; four primitives (extract, encode, score, generate), seven roles |
| Infrastructure | Windows native, Python 3.12 via `uv`, Node 26, SQLite; no Docker |
| Data | Synthetic only; no production PII |
| Licence | Apache-2.0; public repository; Superlinked republish permission |
| Hard dependency | `SIE_API_KEY`; without it the ablation cannot be measured |

---

## 9. Risks (summary)

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Reads as compliance, not engineering | Medium | High | Code-repair framing; PR and tests are the artifact |
| SIE key unavailable | Medium | High | Build non-SIE path first; key gates measurement |
| Scope exceeds the window | High | High | P0 stores only; cut order in the delivery plan |
| Live patch fails on stage | Medium | Medium | Rehearsal, recorded fallback, pre-validated patch set |
| "Any app" claim unproven | Medium | Medium | Surprise store at demo time; adapter interface |

Full register: [`10-delivery-plan.md`](10-delivery-plan.md#6-risk-register).

---

## 10. Recommendation

**Proceed.** The problem is real, the alternative is manual, the proof is objective, and the same loop can be demonstrated end to end on a real codebase within the window. The project should be framed and judged as **code repair with runtime proof**, not as a privacy audit.

**Approval**

| Role | Name | Decision | Date |
|---|---|---|---|
| Project Lead |  |  |  |
| Product Lead |  |  |  |
| Tech Lead |  |  |  |
| Security Lead |  |  |  |
