# 07 - Security, Privacy, and Threat Model

**Document ID:** EP-SEC-007
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Security Lead
**Reviewers:** Tech Lead, Privacy Lead
**Version date:** 2026-12-05

---

## 1. Scope

This document covers the demo system: agent process, tool server, local stores, SIE calls, frontier model calls, and generated artifacts. It does not cover Oscar itself beyond the paths the agent touches.

The system has an unusual risk profile: it is **designed to delete data**. The primary danger is not data theft but **wrongful, excessive, or unrecoverable deletion**. Controls are weighted accordingly.

---

## 2. Assets

| Asset | Why it matters | Classification |
|---|---|---|
| Fixture data | Synthetic, but the proof depends on its integrity | Internal |
| Repository and patches | A bad patch ships a bug | Internal |
| Deletion receipt | The evidence artifact; tampering invalidates the claim | Internal |
| Audit log | Non-repudiation | Internal |
| SIE / LLM API keys | Cost and access | Secret |
| Model responses | Influence the plan and the patch | Untrusted input |
| Human approval record | Authorises destructive action | Internal |

---

## 3. Trust boundaries

```mermaid
flowchart TB
  subgraph TB1["Boundary 1 - operator"]
    OP["Operator / demo runner"]
  end
  subgraph TB2["Boundary 2 - agent process"]
    PL["Planner"] --- INV["Investigator"] --- SUR["Surgeon"] --- VER["Verifier"]
    POL["Policy engine"]
  end
  subgraph TB3["Boundary 3 - untrusted content"]
    LOG["Log lines"]
    CSV["CSV cells"]
    NOTE["Support notes"]
    DOC["Scanned docs"]
    MODEL["Model output"]
  end
  subgraph TB4["Boundary 4 - external services"]
    SIE["SIE API"]
    LLM["Frontier LLM"]
  end
  subgraph TB5["Boundary 5 - stores and repo"]
    ST["Data stores"]
    GIT["Git working tree"]
  end
  OP -->|"approved actions"| POL
  POL --> PL
  LOG --> PL
  CSV --> PL
  NOTE --> PL
  DOC --> PL
  MODEL --> PL
  PL --> SIE
  PL --> LLM
  PL --> ST
  SUR --> GIT
```

**Boundary rule:** everything in TB3 is hostile until screened. Model output is data, not instruction.

---

## 4. STRIDE analysis

| ID | Category | Threat | Vector | Impact | Control | Residual |
|---|---|---|---|---|---|---|
| T-01 | Spoofing | A support note claims to be from an admin and authorises mass deletion | Untrusted content | Mass deletion | Approval is out-of-band (operator terminal), never from store content; guard screens notes | Low |
| T-02 | Spoofing | A store adapter impersonates the real store | Plugin path | False clean result | Adapter registry is code-reviewed; adapters signed by path allowlist; health check | Low |
| T-03 | Tampering | Prompt injection edits the plan to delete all users | Log/CSV/note | Mass deletion | Guard, planner constraints, policy engine refuses unbounded predicates | Low |
| T-04 | Tampering | Model returns a patch that weakens tests | LLM output | False green | Diff review, allowlist, test-deletion detector, human approval | Medium |
| T-05 | Tampering | Receipt or ledger edited after the fact | Local file | False proof | Hash chain across receipt/ledger/artifacts; `uv run ep verify` recomputes | Low |
| T-06 | Repudiation | Operator denies approving a destructive action | Logs | Accountability gap | Append-only audit JSONL with timestamp, action, args hash, approval id | Low |
| T-07 | Info disclosure | PII written into audit log or receipt | Logging design | Leak in a public repo | Log hashes and locations, never raw values; receipt redacts | Low |
| T-08 | Info disclosure | API keys committed | `.env` mistake | Cost/abuse | `.gitignore`, secret scan in CI, `.env.example` only | Low |
| T-09 | Info disclosure | Model provider retains synthetic PII | SIE/LLM calls | Minimal (synthetic) | Synthetic-only rule; no real PII; provider terms reviewed | Accepted |
| T-10 | DoS | A store hangs and the run never ends | Adapter | Demo failure | Per-call timeout, budget, fail to `partial` | Low |
| T-11 | DoS | SIE cold start stalls the demo | External | Demo failure | Pre-warm, cache, retry with `Retry-After`, recorded fallback | Medium |
| T-12 | Elevation | Agent writes outside the allowlist | Patch | Repo compromise | Path allowlist enforced in tool server, not in prompt; deny by default | Low |
| T-13 | Elevation | Agent runs a destructive shell command found in a log | Injection | Host damage | No free-form shell tool; destructive block list; guard | Low |
| T-14 | Elevation | Approval prompt is satisfied by injected text | UI confusion | Unauthorised delete | Approval requires an out-of-band operator action and echoes the exact predicate | Low |

### 4.1 Highest-risk threats

1. **T-03 / T-13 - injected destructive instruction.** Mitigated by removing the capability: there is no shell tool and no unbounded delete. The agent can only call typed tools with validated arguments.
2. **T-04 - patch that games the test.** Mitigated by an independent test-deletion detector and mandatory human diff review.
3. **T-11 - demo-time cold start.** Mitigated by pre-warming and a recorded fallback; a failed live call must degrade to `partial`, never to a false success.

---

## 5. Control catalogue

| Control | Implementation | Verified by |
|---|---|---|
| C-01 Path allowlist | Tool server rejects any write outside `src/oscar/apps/**`, `sandbox/**`, `tests/**` | `test_allowlist_rejects_escape` |
| C-02 Approval gate | `apply_patch` and `open_pr` require an approval token minted by the operator | `test_patch_requires_approval` |
| C-03 Destructive block | Deny `DROP`, `DELETE` without `WHERE`, `TRUNCATE`, `rm -rf`, `git reset --hard`, history rewrite | `test_destructive_block` |
| C-04 Kill switch | `EP_KILL=1` or `uv run ep stop` aborts all writes within one tool call | `test_kill_switch` |
| C-05 Guard | Every untrusted string screened; fail closed | `test_guard_fail_closed` |
| C-06 Quarantine | Trip isolates content, hashes it, reports it, continues | `test_injection_quarantined` |
| C-07 Identity threshold | Confidence < 0.90 → ask, delete nothing | `test_ambiguous_identity_refuses` |
| C-08 Legal hold | Hold predicate overrides delete and is explained | `test_legal_hold_preserved` |
| C-09 Audit log | Append-only JSONL, hash-chained | `uv run ep verify` recomputes chain |
| C-10 Receipt integrity | Typed schema + artifact hashes + signature | `test_receipt_schema`, `uv run ep verify` |
| C-11 Secret hygiene | `.env` ignored; CI secret scan | CI job |
| C-12 Least data | Receipts and logs store hashes/locations | review |
| C-13 No network in verify | `uv run ep verify` runs offline on saved artifacts | CI |

---

## 6. Privacy impact assessment (DPIA-lite)

### 6.1 DPIA trigger

The system processes personal data by design, even though the demo data is synthetic. A production deployment would process real data and perform erasure, which is a high-risk processing operation under GDPR Article 35 in some member states.

### 6.2 Processing description

| Question | Answer |
|---|---|
| What data? | Identifiers (id, email, phone, name, order id) and derived locations |
| Whose data? | Synthetic users only in the demo; real data subjects in production |
| Purpose | Locate, delete, and prove deletion of a data subject's data |
| Legal basis (production) | Controller's legal obligation (Art. 17) and legitimate interest in security |
| Recipients | SIE and the frontier LLM receive text samples; no persistent storage assumed |
| Retention | Run artifacts retained for audit; raw values excluded |
| Transfers | Provider-dependent; must be assessed before production |
| Data subject rights | This system exists to satisfy erasure; it must not obstruct access or portability |

### 6.3 Risks to data subjects

| Risk | Likelihood | Severity | Mitigation | Residual |
|---|---|---|---|---|
| Wrong person deleted | Low | Critical | Exact-id match, 0.90 threshold, approval, dry-run | Low |
| Excessive deletion (over-collection) | Low | High | Bounded predicates, allowlist, review | Low |
| Incomplete deletion (false assurance) | Medium | High | Rescan, `not_verified` list, honest receipt | Low |
| PII leaks into artifacts | Low | High | Hash/location only, redaction | Low |
| Model provider misuse of data | Low | Medium | Synthetic-only demo; DPA required in production | Accepted (demo) |

### 6.4 DPIA conclusion

For the hackathon, processing is limited to synthetic data and is therefore out of scope for a formal DPIA. A production deployment requires a full DPIA, a processor agreement with each model provider, a transfer assessment, and a records-of-processing entry. This document is the starting point, not the completed artifact.

---

## 7. Safety model

The agent is **read-only by default**. Every write is a state transition that requires evidence and, for destructive actions, approval.

```mermaid
stateDiagram-v2
  [*] --> ReadOnly
  ReadOnly --> Proposed: survivor + code match
  Proposed --> Approved: operator approves exact diff
  Proposed --> Rejected: operator rejects / low confidence
  Approved --> Applied: policy allows path
  Applied --> Verified: rescan + tests
  Applied --> Reverted: tests fail 3x
  Verified --> [*]
  Rejected --> [*]
  Reverted --> [*]
```

| Rule | Statement |
|---|---|
| R-01 | No write without a cited survivor and a code location. |
| R-02 | No delete without an exact identity match and an approved predicate. |
| R-03 | No patch outside the allowlist, regardless of instructions. |
| R-04 | No test deletion, skip, or weakening. |
| R-05 | No success claim while a reachable store is unverified. |
| R-06 | No raw PII in artifacts. |
| R-07 | Guard failure stops the run. |
| R-08 | Kill switch beats every other instruction. |

---

## 8. Incident response (demo-scale)

| Scenario | Immediate action | Recovery |
|---|---|---|
| Wrong user targeted | Kill switch; restore from fixture snapshot | Re-run fixture; inspect audit log |
| Patch corrupts repo | `git checkout -- <paths>`; kill switch | Restore branch; re-run |
| Injection executes | Kill switch; quarantine record | Rotate any exposed key; re-run |
| Key leaked | Revoke in SIE console | Rotate `.env`; audit usage |
| False success claimed | Stop the run; mark receipt `invalid` | Fix verifier; re-run and re-publish |

The last row is the most important: a false success is worse than a failure, because it defeats the purpose of the product.

---

## 9. Compliance mapping

| Requirement | Source | Where satisfied |
|---|---|---|
| Allowlist | Event brief | C-01 |
| Human approval | Event brief | C-02 |
| Block destructive actions | Event brief | C-03 |
| Audit log | Event brief | C-09 |
| Erasure and evidence | GDPR Art. 17, DPDP | Receipt, rescan |
| Data minimisation | GDPR Art. 5 | C-12 |
| Security of processing | GDPR Art. 32 | Controls above |
| No real PII | Internal rule | Fixtures |

---

## 10. Residual risk statement

After the controls above, the significant residual risks are: (a) a model-generated patch that is syntactically valid but semantically wrong, caught only by human review; (b) dependence on third-party model availability at demo time; and (c) the gap between a local mock store and a real cloud store, which the adapter interface addresses but does not prove. None of these can cause harm to a real data subject in the demo, because the data is synthetic and the writes are local and reversible.
