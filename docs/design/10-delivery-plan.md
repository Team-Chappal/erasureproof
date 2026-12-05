# 10 - Delivery Plan

**Document ID:** EP-PLN-010
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Project Lead
**Reviewers:** All leads
**Version date:** 2026-12-05

---

## 1. Delivery objective

Ship a working, reproducible ErasureProof demo by **2026-12-07**, with the Alice proof, the SIE ablation, the safety demonstration, and the typed receipt complete. Everything else is negotiable.

The plan is built backwards from the submission deadline, not forwards from the idea.

---

## 2. Constraints

| Constraint | Effect |
|---|---|
| Deadline 2026-12-07 | Two build days; no research after 2026-12-05 |
| One builder (plus review) | Strict P0/P1 split; no parallel nice-to-haves |
| Windows, no Docker | Python 3.12 + `uv`, SQLite, local files |
| SIE key availability | Measurement gated; non-SIE path built first |
| Public repo | No secrets, no real PII, licence from day one |
| Judging is live | Demo must be rehearsed and have a fallback |

---

## 3. Workstreams

| WS | Deliverable | Owner | Depends on |
|---|---|---|---|
| WS-1 | Repo skeleton, config, fixture, `uv run ep` CLI targets (optional `make` aliases) | Tech Lead | - |
| WS-2 | Six store adapters + conformance tests | Tech Lead | WS-1 |
| WS-3 | SIE client, role map, cache, retries | AI Engineer | WS-1 |
| WS-4 | Agent roles: Planner, Investigator, Surgeon, Verifier, Synthesizer | AI Engineer | WS-2, WS-3 |
| WS-5 | Policy engine: allowlist, approval, block list, kill switch | Security Lead | WS-1 |
| WS-6 | Receipt, ledger, audit, `score.py`, `uv run ep verify` | QA Lead | WS-4, WS-5 |
| WS-7 | Case harness: Alice, Bob, Carol | QA Lead | WS-4 |
| WS-8 | Ablation harness | AI Engineer | WS-7 |
| WS-9 | Docs, README, demo script, submission | Project Lead | all |

---

## 4. Critical path

```mermaid
flowchart LR
  A["WS-1 skeleton"] --> B["WS-2 adapters"]
  A --> C["WS-3 SIE client"]
  B --> D["WS-4 agent loop"]
  C --> D
  A --> E["WS-5 policy"]
  D --> F["WS-7 Alice case"]
  E --> F
  F --> G["WS-6 proof + verify"]
  F --> H["WS-8 ablation"]
  G --> I["WS-9 submission"]
  H --> I
```

The critical path is **skeleton → adapters → agent loop → Alice → verify**. Any slip there consumes the buffer. Policy can be built in parallel but must land before Alice is declared done. Ablation is off the critical path until verify works.

---

## 5. Schedule

### Day 0 - 2026-12-05 (documentation freeze)

| Time | Work | Exit criterion |
|---|---|---|
| AM | Finalise charter and docs index | Docs 00-13 drafted |
| PM | Repo cleanup, skills pinned, README | Clean tree, README compliant |
| PM | Skeleton: `pyproject`, `config.yaml`, CLI entry points, fixture seed, Oscar boot | `uv run ep fixture` and `ep app up` work |
| Eve | Adapter interfaces + S1/S2 | Two adapters pass conformance |

**Freeze:** no new ideas after Day 0. New ideas go to a `BACKLOG.md` and are ignored until submission.

### Day 1 - 2026-12-06 (core loop)

| Block | Work | Exit criterion |
|---|---|---|
| 1 | S3/S4 adapters; S5/S6 stubs | All P0 adapters pass conformance |
| 2 | Real Oscar order over HTTP + log adapter | `test_order_confirmation_does_not_log_email` fails before the patch and passes after |
| 3 | SIE client + extract/encode/rerank | One end-to-end SIE call cached |
| 4 | Planner + Investigator | Investigator calls tools, returns grounded hits |
| 5 | Surgeon + Verifier | One patch applied, tested, rescanned |
| 6 | Alice case end to end | 4 → 0 survivors |
| 7 | Policy engine wired: allowlist, approval, destructive block, kill switch | All safety tests pass, including a denied `DELETE` |
| Eve | Receipt + ledger + audit | Receipt validates; chain verifies |

**Gate G1 (end of Day 1):** Alice runs end to end and the receipt is valid. If G1 is missed, cut Bob/Carol to the next morning and protect Alice.

### Day 2 - 2026-12-07 (proof and submission)

| Block | Work | Exit criterion |
|---|---|---|
| 1 | Bob and Carol cases | Refusal + quarantine + hold pass |
| 2 | Ablation harness | `compare.json` produced |
| 3 | `score.py` + `uv run ep verify` | Offline PASS on saved run |
| 4 | README numbers from `score.py` | No hand-typed numbers |
| 5 | Demo rehearsal ×2 | Both twists work; fallback ready |
| 6 | Submission: licence, public repo, checklist | Submitted before deadline |
| Buffer | Fix-forward only | No new features |

**Gate G2 (midday Day 2):** `uv run ep verify` passes. If not, freeze features and fix the proof.

---

## 6. Scope and cut order

### P0 - cannot cut

1. Alice end to end: 4 → 0 across S1-S4.
2. Receipt + ledger + audit + `uv run ep verify`.
3. Allowlist, approval, destructive block, kill switch.
4. One regression test per repaired store.
5. README compliance and licence.
6. A working demo with a fallback recording.

### P1 - cut in this order

| Order | Item | Cost if cut |
|---|---|---|
| 1 | OCR store | Lose one SIE capability demo |
| 2 | Surprise store | Lose the "any app" flourish; adapter interface still shown |
| 3 | Carol legal hold | Lose one honest-exception case |
| 4 | S5/S6 stores | Lose two P1 stores; headline unchanged |
| 5 | Carol injection | Lose the guard demo; safety still shown by block/kill |
| 6 | Bob | **Last resort** - the refusal is a brief requirement |

If Bob or the ablation is cut, the submission must say so explicitly rather than imply coverage.

### P2 - never in this window

Web UI, real cloud connectors, multi-app support, auth, dashboards, model fine-tuning, benchmark suite.

---

## 7. RACI

| Activity | PL | Product | Tech | AI | QA | Security |
|---|---|---|---|---|---|---|
| Scope and cut decisions | A/R | C | C | I | C | C |
| Fixture and adapters | I | I | A/R | C | C | I |
| Agent roles | I | I | A | R | C | C |
| SIE integration | I | I | A | R | C | C |
| Policy and safety | A | I | C | C | C | R |
| Proof pipeline | A | I | C | C | R | C |
| Docs and README | A/R | C | C | C | C | C |
| Demo and submission | A/R | C | C | C | C | C |

---

## 8. Milestones

| ID | Milestone | Date | Evidence |
|---|---|---|---|
| M0 | Docs frozen | 2026-12-05 | `docs/` committed |
| M1 | Fixture + P0 adapters | 2026-12-05 | conformance tests |
| M2 | Alice 4 → 0 | 2026-12-06 | `runs/alice/` |
| M3 | Safety tests green | 2026-12-06 | test report |
| M4 | Bob + Carol | 2026-12-07 | `runs/bob/`, `runs/carol/` |
| M5 | Ablation measured | 2026-12-07 | `compare.json` |
| M6 | `uv run ep verify` offline | 2026-12-07 | CI log |
| M7 | Submitted | 2026-12-07 | repo tag `v1.0-submission` |

---

## 9. Risk register

| ID | Risk | L | I | Score | Mitigation | Owner | Trigger |
|---|---|---|---|---|---|---|---|
| R-01 | SIE key unavailable | M | H | 6 | Request key Day 0; if absent by Day 1 noon, install `sie-server[local]` and point `SIE_BASE_URL` at `localhost:8080`; if that fails, run recorded cassettes and label every number `replayed` | PL | no key by Day 1 noon |
| R-02 | Alice loop not working by G1 | M | H | 6 | Cut P1 immediately; pair on Investigator | Tech | G1 missed |
| R-03 | Cold start stalls demo | H | M | 6 | Pre-warm; cache; recorded fallback | AI | first 503 |
| R-04 | Patch fails on stage | M | M | 4 | Rehearse; pre-validated patch; show recorded fallback | Tech | 2 failed rehearsals |
| R-05 | Scope creep | H | H | 9 | Freeze; P1 cut order | PL | any P2 work |
| R-06 | Prompt injection breaks guard | L | H | 3 | Fail closed; quarantine; test | Security | guard test fail |
| R-07 | False success claimed | L | H | 3 | Verifier is independent; `uv run ep verify` blocks publish | QA | mismatch |
| R-08 | Windows path issues | M | M | 4 | Pathlib everywhere; CI on Windows | Tech | first failure |
| R-09 | Judge sees "compliance" | M | H | 6 | Lead with code repair, PR, tests | PL | Q&A |
| R-10 | Repo not public / licence wrong | L | H | 3 | Checklist Day 0 | PL | checklist |
| R-11 | Live Oscar order will not complete on Windows with SQLite | M | H | 6 | Minimal settings module; pre-seeded basket and address; drive only the payment step over HTTP; test-client run is a labelled last resort | Tech | first order fails |
| R-12 | Baseline accidentally finds everything, flattening the ablation | M | M | 4 | Freeze gold set; hold-out perturbation; publish the real number either way | AI | baseline recall equals SIE |

Scores are L×I on a 1-3 scale. R-05 is the highest and the most controllable.

---

## 10. Communication

| Cadence | What | Output |
|---|---|---|
| Start of day | 15-min plan: gate, cut, owner | Updated board |
| Midday | Gate check against exit criterion | Go / cut / fix |
| End of day | Demo the artifact, not the slides | Recorded run |
| Any safety failure | Immediate stop-the-line | Fixed before other work |

---

## 11. Definition of ready / done

**Ready to build:** acceptance criterion exists, test exists or is written first, path is in the allowlist, fixture exists.

**Done:** test green, artifact saved, receipt updated, `uv run ep verify` still passes, docs updated if behaviour changed.

---

## 12. Post-submission

If there is time after submission, in order: real GitHub PR integration, a second repository to prove generality, a real cloud adapter, OCR store, and a hosted demo. None of these may destabilise the submitted tag.

---

## 13. Contingency: the 24-hour version

If the build falls a full day behind, the fallback is:

- S1, S2 only (database + log).
- Alice only.
- Five SIE roles (extract, dense embed, sparse embed, rerank, guard); drop classification and OCR.
- One patch, one test.
- Receipt + verify still complete.
- Bob and Carol demonstrated as recorded transcripts, labelled as such.

This still satisfies the core brief: real repo, real tool use, meaningful SIE, self-verification, safety, one measured ablation, one refusal. It is a smaller true thing, not a larger false one.
