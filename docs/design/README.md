> **Pre-build design set (2026-12-05).** Superseded where it differs from the code. See [BUILT-VS-DESIGN.md](BUILT-VS-DESIGN.md) for every change and the top-level [README](../../README.md) for the current system.

# ErasureProof - Project Documentation

**Document ID:** EP-DOC-000
**Version:** 1.0
**Status:** Draft for approval
**Classification:** Public (open source)
**Owner:** Project Lead
**Version date:** 2026-12-05

This is the documentation index for ErasureProof. It is the entry point for engineers, reviewers, judges, and future maintainers. The project charter is [`ERASUREPROOF.md`](ERASUREPROOF.md); everything below elaborates it.

---

## 1. Reading order

| # | Document | What it answers | Primary audience |
|---|---|---|---|
| J | [`00-judging-map.md`](00-judging-map.md) | Where is the evidence for each scored requirement? | Judges, Project Lead |
| 0 | [`ERASUREPROOF.md`](ERASUREPROOF.md) | What are we building, and why this way? | Everyone |
| 1 | [`01-business-case.md`](01-business-case.md) | Why does this exist, who pays for the problem, what does success mean? | Product, sponsors, judges |
| 2 | [`02-prd.md`](02-prd.md) | What exactly must the product do, for whom, with what acceptance criteria? | Product, engineering, QA |
| 3 | [`03-solution-architecture.md`](03-solution-architecture.md) | How is it built, how do the parts talk, how does it fail? | Engineering, security |
| 4 | [`04-adrs.md`](04-adrs.md) | Why were the irreversible choices made this way? | Engineering, reviewers |
| 5 | [`05-sie-integration.md`](05-sie-integration.md) | Which SIE models, for which job, with what contracts and costs? | Engineering, judges |
| 6 | [`06-data-and-stores.md`](06-data-and-stores.md) | What data exists, where does PII live, what does deletion mean per store? | Engineering, privacy |
| 7 | [`07-security-privacy.md`](07-security-privacy.md) | What can go wrong, what are the controls, what risk remains? | Security, privacy, legal |
| 8 | [`08-test-and-acceptance.md`](08-test-and-acceptance.md) | How do we know it works, and when is it done? | QA, engineering, judges |
| 9 | [`09-observability-proof.md`](09-observability-proof.md) | How is every claim measured, logged, and re-derived? | Engineering, judges |
| 10 | [`10-delivery-plan.md`](10-delivery-plan.md) | Who does what, by when, with which risks and cut order? | Project lead, team |
| 11 | [`11-operations-runbook.md`](11-operations-runbook.md) | How do I run it, debug it, stop it, and recover it? | On-call, demo operator |
| 12 | [`12-interface-spec.md`](12-interface-spec.md) | What are the exact tool, receipt, and adapter contracts? | Engineering |
| 13 | [`13-demo-script.md`](13-demo-script.md) | What happens on stage, minute by minute, with fallbacks? | Demo operator, judges |
| 14 | [`14-submission-checklist.md`](14-submission-checklist.md) | What must be true before we submit, and how do we verify it? | Project Lead, QA |
| 15 | [`15-claims-register.md`](15-claims-register.md) | What exactly do we claim, and what proves each claim? | QA, judges |
| 16 | [`16-build-guide.md`](16-build-guide.md) | How is it actually implemented: modules, algorithms, prompts, build order? | Engineering |
| 17 | [`17-evaluation-protocol.md`](17-evaluation-protocol.md) | How is the with/without-SIE number produced, matched, and defended? | QA, judges |

---

## 2. Document control

| ID | Document | Owner | Reviewers | Status | Version |
|---|---|---|---|---|---|
| EP-DOC-000 | Documentation index | Project Lead | Tech Lead | Draft | 1.0 |
| EP-BC-001 | Business case | Product Lead | Project Lead, Tech Lead | Draft | 1.0 |
| EP-PRD-002 | Product requirements | Product Lead | Tech Lead, QA, Security | Draft | 1.0 |
| EP-SAD-003 | Solution architecture | Tech Lead | Security, QA | Draft | 1.0 |
| EP-ADR-004 | Architecture decisions | Tech Lead | Project Lead | Draft | 1.0 |
| EP-SIE-005 | SIE integration | AI Engineer | Tech Lead | Draft | 1.0 |
| EP-DAT-006 | Data and stores | Tech Lead | Privacy, QA | Draft | 1.0 |
| EP-SEC-007 | Security and privacy | Security Lead | Tech Lead, Privacy | Draft | 1.0 |
| EP-QA-008 | Test and acceptance | QA Lead | Tech Lead | Draft | 1.0 |
| EP-OBS-009 | Observability and proof | AI Engineer | QA, Tech Lead | Draft | 1.0 |
| EP-PLN-010 | Delivery plan | Project Lead | All leads | Draft | 1.0 |
| EP-OPS-011 | Operations runbook | Tech Lead | On-call | Draft | 1.0 |
| EP-API-012 | Interface specification | Tech Lead | AI Engineer | Draft | 1.0 |
| EP-DEMO-013 | Demo script | Project Lead | Demo operator | Draft | 1.0 |
| EP-SUB-014 | Submission checklist | Project Lead | QA Lead | Draft | 1.0 |
| EP-CLM-015 | Claims register | QA Lead | Project Lead | Draft | 1.0 |
| EP-BLD-016 | Build guide | Tech Lead | AI Engineer, QA | Draft | 1.0 |
| EP-EVAL-017 | Evaluation protocol | AI Engineer | QA Lead, Tech Lead | Draft | 1.0 |
| EP-JDG-018 | Judging map | Project Lead | QA Lead, Tech Lead | Draft | 1.0 |

**Status legend:** Draft â†’ In review â†’ Approved â†’ Superseded. Mark a document Approved before citing it in the submission.

---

## 3. Source-of-truth rules

1. The official event brief ([`problem-statement.md`](problem-statement.md)) outranks every internal document.
2. [`ERASUREPROOF.md`](ERASUREPROOF.md) is the charter. If a detail document contradicts it, the charter wins until an ADR changes it.
3. Numbers in the README must come from `score.py`, not from prose. Any document that quotes a number marks it `target` or `measured`.
4. A decision that is expensive to reverse gets an ADR. A decision that is cheap to reverse stays in the PRD or the code.
5. Documentation drift is a defect. [`documentation-and-adrs`](https://skills.sh/addyosmani/agent-skills/documentation-and-adrs) is the review lens: if the code and the doc disagree, the doc is wrong until proven otherwise.

---

## 4. Glossary

| Term | Meaning |
|---|---|
| **Survivor** | A copy of the user's PII that remains in a store after the app's deletion path runs. |
| **Store** | Any place the app writes user data: database, log, cache, CSV export, email outbox, backup. |
| **P0 / P1 store** | P0 is required for the demo (DB, log, CSV, email). P1 is stretch (cache, backup). |
| **Investigator** | The agent role that gathers evidence through tools; no structured output, so it cannot skip tools. |
| **Surgeon** | The agent role that applies minimal patches and regression tests. |
| **Verifier** | The agent role that reruns the app, rescans stores, and runs the suite. |
| **Synthesizer** | The agent role that turns verified evidence into a typed receipt; no tools. |
| **Receipt** | A typed, hash-bearing record of what was deleted, what survived, what was fixed, and what was not verified. |
| **Ablation** | The same run with SIE disabled, to measure what SIE actually contributes. |
| **Legal hold** | A retention rule that forbids deletion of a record (e.g., financial records kept seven years). |
| **Kill switch** | A single flag or command that halts all writes immediately. |
| **Verified run** | A saved run whose manifest pins inputs, models, artifacts, and hashes so the numbers can be re-derived offline. |

---

## 5. Change control

| Change type | Who approves | Record |
|---|---|---|
| New or reversed architecture decision | Tech Lead + Project Lead | New ADR in `04-adrs.md` |
| Requirement added or removed | Product Lead | PRD change log + traceability matrix |
| Security control weakened | Security Lead | Security review note + ADR |
| Published number changed | QA Lead | New `verified-run/` bundle, `score.py` output |
| Scope cut | Project Lead | Delivery plan + demo script |

Every document carries a version and a version date. The submission freezes at the version tagged `v1.0-submission`.

---

## 6. Related external references

- Event brief: [`problem-statement.md`](problem-statement.md)
- SIE model catalog and environment: [`hackathon-context.md`](hackathon-context.md)
- SIE documentation snapshot: [`sie/`](sie/)
- Decision research: [`../research/council-v6/`](../research/council-v6/), [`../research/council-v7/`](../research/council-v7/)
