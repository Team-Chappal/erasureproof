# 14 - Submission Checklist

**Document ID:** EP-SUB-014
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Project Lead
**Reviewers:** All leads
**Version date:** 2026-12-05

---

## 1. Usage

Work top to bottom. Every unchecked box is a submission risk. The gate at the end is binary: do not submit until it passes.

Tag the frozen state `v1.0-submission` only after section 9 is complete.

---

## 2. Event requirements (hard gates)

| # | Requirement | Where | Done |
|---|---|---|---|
| E-01 | Track 2: real repo / running system / history | `.repos/django-oscar`, real code paths | ☐ |
| E-02 | SIE used meaningfully beyond one embeddings call | Four SIE primitives (extract, encode, score, generate), seven roles | ☐ |
| E-03 | Tools / MCP used | Twelve typed MCP tools | ☐ |
| E-04 | Self-verification | Verifier rescan + `uv run ep verify` | ☐ |
| E-05 | Allowlist | Policy engine C-01 | ☐ |
| E-06 | Human approval | C-02, approval token bound to diff hash | ☐ |
| E-07 | Destructive actions blocked | C-03 | ☐ |
| E-08 | Audit log | C-09, hash-chained JSONL | ☐ |
| E-09 | Three real cases | Alice, Bob, Carol | ☐ |
| E-10 | One measured with-vs-without-SIE number | `ablation/compare.json` | ☐ |
| E-11 | One blocked action or honest uncertainty | Injection quarantine + S6b 403 | ☐ |
| E-12 | Live runtime reproduction | a real order over HTTP makes the app's logger write the email at `communication/utils.py:133` | ☐ |
| E-13 | A destructive action is actually blocked | `DELETE` without `WHERE` denied and logged | ☐ |
| E-14 | MCP server usable externally | `ep mcp --serve` plus an external client | ☐ |
| E-15 | Token or time ablation | `K_diag` and `T_diag` in `compare.json` | ☐ |

### 2.1 Admin gates

These are not engineering, but a missed one can void the submission.

| # | Check | Done |
|---|---|---|
| AD-01 | Every team member registered on Luma with exactly the same team name | ☐ |
| AD-02 | One member named team lead | ☐ |
| AD-03 | Kiro credits RSVP submitted by Dec 5 if the team wants them | ☐ |
| AD-04 | Public repo URL, submission tag, and video link ready for the form | ☐ |
| AD-05 | $500 SIE grant requested only after shortlisting; not a build dependency | ☐ |

---

## 3. README requirements

| # | Requirement | Check | Done |
|---|---|---|---|
| R-01 | First content line is **Workflow:** | after the title | ☐ |
| R-02 | Second content line is **Input:** | exact label | ☐ |
| R-03 | Third content line is **Action:** | exact label | ☐ |
| R-04 | Fourth content line is **Proof:** | exact label | ☐ |
| R-05 | Contains exactly: “Superlinked has permission to republish this project as an example.” | verbatim sentence | ☐ |
| R-06 | Apache-2.0 or MIT | `LICENSE`, `NOTICE`, README | ☐ |
| R-07 | Public repository | remote visibility | ☐ |
| R-08 | No unmeasured number presented as measured | every target labelled | ☐ |
| R-09 | One-command demo and one-command verify | `uv run ep demo`, `uv run ep verify` | ☐ |
| R-10 | Headline is occurrence recall, with post-repair survivors; every supporting number is labelled with its scope | README and report agree | ☐ |

---

## 4. Repository hygiene

| # | Check | Done |
|---|---|---|
| H-01 | `.env` not tracked; `.env.example` present | ☐ |
| H-02 | No real PII in any file, artifact, cassette, or commit | ☐ |
| H-03 | No secrets in git history (scan with `gitleaks` or equivalent) | ☐ |
| H-04 | `.gitignore` covers `.venv`, caches, `.repos`, `runs`, `.sie-cache`, `sandbox/stores` | ☐ |
| H-05 | `verified-run/` committed and immutable | ☐ |
| H-06 | Licence and NOTICE present and correct | ☐ |
| H-07 | No dead links in README or docs | ☐ |
| H-08 | Repo clones clean and `uv run ep test` passes | ☐ |
| H-09 | Skills pinned in `skills-lock.json`; no unreviewed skill scripts | ☐ |
| H-10 | Large binaries and recordings stored outside git or via release | ☐ |
| H-11 | Frontier model ID and prompts are pinned and hashed in the manifest | ☐ |

---

## 5. Evidence bundle

| # | Artifact | Path | Done |
|---|---|---|---|
| V-01 | Alice receipt | `verified-run/receipt.json` | ☐ |
| V-02 | Alice manifest | `verified-run/manifest.json` | ☐ |
| V-03 | Diff | `verified-run/diff.patch` | ☐ |
| V-04 | Test report | `verified-run/test-report.txt` | ☐ |
| V-05 | Ledger | `verified-run/ledger.json` | ☐ |
| V-06 | Audit log | `verified-run/audit.jsonl` | ☐ |
| V-07 | Ablation comparison | `verified-run/ablation/compare.json` | ☐ |
| V-08 | Store fingerprints before/after | in receipt | ☐ |
| V-09 | `uv run ep verify` output | `verified-run/verify.txt` | ☐ |
| V-10 | Bob refusal receipt | `runs/bob/…/receipt.json` | ☐ |
| V-11 | Carol quarantine + hold receipt | `runs/carol/…/receipt.json` | ☐ |
| V-12 | Demo recording (fallback) | release asset or link | ☐ |
| V-13 | Live order-confirmation leak log | `verified-run/live-leak.log` | ☐ |
| V-14 | Denied destructive action | `verified-run/audit.jsonl` `denied` entry | ☐ |
| V-15 | Token ledger per arm | `verified-run/ablation/tokens.json` | ☐ |

---

## 6. Claims register reconciliation

Every row in [`15-claims-register.md`](15-claims-register.md) must be `measured` or explicitly `target`/`not claimed`. No row may be `measured` without a V-artifact above.

| Check | Done |
|---|---|
| All `measured` claims link to an artifact | ☐ |
| All targets labelled in README | ☐ |
| Any unfavourable result published as-is | ☐ |
| No claim depends on a store that was skipped | ☐ |

---

## 7. Demo readiness

| # | Check | Done |
|---|---|---|
| D-01 | Full run under 8 minutes | ☐ |
| D-02 | Rehearsed twice end to end | ☐ |
| D-03 | Approval gate visible and explained | ☐ |
| D-04 | Kill switch tested | ☐ |
| D-05 | Surprise store works or is cut | ☐ |
| D-06 | 403 store shows `not_verified` | ☐ |
| D-07 | Fallback recording ready | ☐ |
| D-08 | Opening safety line rehearsed | ☐ |
| D-09 | Q&A answers rehearsed | ☐ |
| D-10 | No secrets or real PII on screen | ☐ |
| D-11 | Live order-confirmation leak reproduced on screen | ☐ |
| D-12 | Denied `DELETE` shown from the audit log | ☐ |
| D-13 | Occurrence-recall and token lines read from `verify`, not typed | ☐ |

---

## 8. Judge-facing package

| # | Item | Done |
|---|---|---|
| J-01 | README is the entry point and is self-contained | ☐ |
| J-02 | `docs/README.md` indexes the document set | ☐ |
| J-03 | Architecture diagram renders (Mermaid) | ☐ |
| J-04 | Receipt schema documented | ☐ |
| J-05 | Ablation table with both modes | ☐ |
| J-06 | Safety table with evidence | ☐ |
| J-07 | Honest limitations section | ☐ |
| J-08 | Reproduce instructions tested on a clean machine | ☐ |

---

## 9. Final gate

Submit only when all are true:

- [ ] `uv run ep verify` exits 0 on the committed `verified-run/`.
- [ ] Alice 4 → 0 across reachable P0 stores, Dave untouched.
- [ ] A real order over HTTP reproduces the leak at `communication/utils.py:133`; the regression test fails before the patch and passes after; `checkout/views.py:87` is listed as a latent writer.
- [ ] The receipt's `not_verified[]` is non-empty and explained.
- [ ] Bob refused; Carol held; injection quarantined.
- [ ] A `DELETE` without `WHERE` is denied and the denial is in the audit log.
- [ ] Ablation numbers exist (occurrence recall, baseline vs SIE survivors, token delta), whatever they say.
- [ ] README satisfies R-01…R-10.
- [ ] Licence, public repo, republish sentence.
- [ ] No real PII, no secrets.
- [ ] Demo rehearsed; fallback ready.
- [ ] Tag `v1.0-submission`; push.

**If any box is unchecked, the submission is not ready.** Cut scope, do not cut truth.

---

## 10. Submission note template

```
Project: ErasureProof
Track: 2 - Agentic Engineering
Repo: <public url>
Tag: v1.0-submission
What it does: <one sentence>
SIE roles: <list>
Measured: survivors 4 -> 0; occurrence recall X% -> Y%; baseline repair leaves 3 stores dirty, SIE 0; tokens Z% fewer (with/without SIE)
Not measured / not verified: <list>
Safety demonstrated: allowlist, approval, destructive block, kill switch, guard, audit
Known limitations: local mock stores; one repository; no automatic merge
```
