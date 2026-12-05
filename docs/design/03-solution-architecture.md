# 03 - Solution Architecture

**Document ID:** EP-SAD-003
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Tech Lead
**Reviewers:** Security Lead, QA Lead
**Version date:** 2026-12-05

---

## 1. Context (C4 level 1)

```mermaid
flowchart LR
  U["Privacy / Platform Engineer"] -->|"user id, repo, config"| A["ErasureProof Agent"]
  A -->|"scan, read, patch, test"| T["Tool Server (MCP)"]
  T --> DB[("SQLite")]
  T --> LOG[("JSON log")]
  T --> CSV[("CSV export")]
  T --> MAIL[("Email outbox")]
  T --> CACHE[("Cache directory")]
  T --> BAK[("Backup zip")]
  A -->|"extract, embed, rerank, classify, guard, OCR"| SIE["SIE Serverless"]
  A -->|"diff, tests, PR"| REPO["Git repository"]
  A -->|"receipt + evidence"| U
```

The agent is a local process. It reads a real repository and a running app, calls SIE for specialist model work, and writes only through an allowlisted tool server. No production system is touched.

---

## 2. Logical architecture (C4 level 2)

```mermaid
flowchart TB
  subgraph Orchestration["Agent orchestration"]
    P["Planner<br/>choose store + hypothesis"]
    I["Investigator<br/>tools only, no structured output"]
    SU["Surgeon<br/>patch + regression test"]
    V["Verifier<br/>rerun + rescan + tests"]
    SY["Synthesizer<br/>typed receipt, no tools"]
    POL["Policy Engine<br/>allowlist, approval, holds, kill switch"]
  end

  subgraph Tooling["Tool server (MCP)"]
    TR["trace_user"]
    SC["scan_store"]
    SR["search_code / read_file"]
    AP["apply_patch / add_test"]
    RT["run_tests / git_diff / open_pr"]
    RA["request_approval"]
  end

  subgraph Adapters["Store adapters"]
    A1["SQLite adapter"]
    A2["Log adapter"]
    A3["CSV adapter"]
    A4["Email adapter"]
    A5["Cache adapter (P1)"]
    A6["Backup adapter (P1)"]
  end

  subgraph External["External services"]
    SIE["SIE: extract, encode, score, generate<br/>(7 roles, 4 primitives)"]
    LLM["Frontier LLM via llm/client.py: plan + synthesize"]
  end

  P --> I
  P --> SU
  P --> V
  P --> SY
  POL --> I
  POL --> SU
  POL --> V
  I --> TR
  I --> SC
  I --> SR
  SU --> AP
  SU --> RT
  V --> RT
  SC --> A1
  SC --> A2
  SC --> A3
  SC --> A4
  SC --> A5
  SC --> A6
  I --> SIE
  SU --> SIE
  SY --> LLM
  P --> LLM
```

### Component responsibilities

| Component | Responsibility | Must not |
|---|---|---|
| **Planner** | Choose the next store, state a hypothesis, enforce budget and stop conditions | Execute tools or edit files |
| **Investigator** | Gather evidence through tools; return grounded hits | Emit a final answer without calling tools |
| **Surgeon** | Apply a minimal patch and one regression test per survivor | Write outside the allowlist; delete tests |
| **Verifier** | Rerun the app, rescan stores, run the suite, compare to baseline | Declare success without a zero-survivor rescan |
| **Synthesizer** | Turn verified evidence into a typed `DeletionReceipt` | Call tools or invent evidence |
| **Policy Engine** | Enforce allowlist, approval, legal hold, kill switch | Be optional or bypassable |
| **Tool Server** | Expose typed, auditable operations over MCP | Accept unvalidated arguments |
| **Store Adapter** | One interface per store: scan, delete, purge | Share a single hardcoded schema |
| **LLM client** | Pin provider/model/seed; retry; record prompt and completion tokens per stage | Be called outside the ledger; silently change model |
| **App harness** | Boot Oscar on SQLite (`ep app up`) and drive one real checkout (`ep leak`) | Seed the leak row directly |

---

## 3. Agent loop

```mermaid
sequenceDiagram
  autonumber
  participant P as Planner
  participant I as Investigator
  participant T as Tool Server
  participant S as SIE
  participant Su as Surgeon
  participant V as Verifier
  participant Sy as Synthesizer

  P->>I: inspect(store, hypothesis)
  I->>T: trace_user(user_id)
  I->>T: scan_store(store, identifiers)
  T->>S: extract PII from free text
  T->>S: embed + rerank candidates
  T-->>I: hits with file/line/confidence
  I-->>P: evidence
  P->>Su: repair(survivors)
  Su->>T: search_code(writer)
  Su->>T: apply_patch(diff)
  Su->>T: add_test(store, user)
  Su-->>P: diff + tests
  P->>V: verify()
  V->>T: run_tests()
  V->>T: re_scan()
  V-->>P: 0 survivors + green suite
  P->>Sy: synthesize(receipt)
  Sy-->>P: DeletionReceipt
```

### Stop conditions

| Condition | Outcome |
|---|---|
| 0 survivors across reachable P0 stores + tests green | `verified` |
| Any store unreachable | `partial`, with `not_verified[]` |
| Identity confidence < 0.90 | `needs_input`, no deletion; a recorded confirmation token resumes |
| Guard trip | `quarantined`, no destructive action |
| Patch fails 3× | `reverted`, escalate |
| Budget exhausted | `partial`, with reason |

The loop is deliberately small. The intelligence is in choosing the next store, interpreting evidence, and knowing when to stop - not in a long prompt.

---

## 4. Trust boundaries and data flow

```mermaid
flowchart LR
  subgraph Untrusted["Untrusted content"]
    NOTE["Support note"]
    LOGS["Log lines"]
    CSVIN["CSV cells"]
    DOC["Scanned ticket"]
  end

  subgraph Guard["Guard boundary"]
    G["Qwen3Guard<br/>fail closed"]
    Q["Quarantine"]
  end

  subgraph Trusted["Trusted orchestration"]
    PLAN["Planner"]
    INV["Investigator"]
    SUR["Surgeon"]
  end

  NOTE --> G
  LOGS --> G
  CSVIN --> G
  DOC --> G
  G -->|"clean"| PLAN
  G -->|"trip"| Q
  PLAN --> INV
  INV --> SUR
```

**Rule:** no untrusted string reaches the planner or the patcher without passing the guard. A trip quarantines the content, records its hash, and continues with the remaining evidence. The guard fails closed: if the guard model is unavailable, the run stops rather than proceeding unguarded.

---

## 5. Deployment topology

| Layer | Demo deployment | Production-shaped deployment |
|---|---|---|
| Agent | Local Python process | Container / job runner |
| Tool server | Local MCP over stdio | MCP over streamable HTTP |
| Stores | SQLite + files | Real DB, object store, log pipeline |
| SIE | Serverless | Self-hosted SIE cluster |
| LLM | Frontier API | Frontier or self-hosted |
| Evidence | Local `verified-run/` | Object store + audit DB |
| Secrets | `.env` (gitignored) | Secret manager |

The demo deliberately uses the left column. The right column shows the same contracts without changing the agent.

---

## 6. Non-functional mapping

| NFR | Architectural mechanism |
|---|---|
| NFR-01 determinism | Fixed fixtures, pinned model IDs, normalized identifiers, repeat ×3 |
| NFR-02 performance | P0 stores only; batch encode; cache model responses |
| NFR-03 reliability | Fail-closed guard; retries with backoff; revert on failed patch |
| NFR-04 security | Allowlist, approval gate, kill switch, synthetic data |
| NFR-05 observability | Ledger, receipt, audit JSONL |
| NFR-06 portability | Python 3.12 + `uv`; no Docker requirement |
| NFR-07 reproducibility | `verified-run/manifest.json` + `score.py` + `uv run ep verify` |
| NFR-08 usability | `uv run ep demo`, `uv run ep verify` |
| NFR-09 maintainability | `config.yaml` role map; adapter interface |
| NFR-10 compliance | Apache-2.0; republish line; no real PII |

---

## 7. Failure modes and degradation

| Failure | Detection | Behaviour |
|---|---|---|
| SIE model cold start (503) | `MODEL_LOADING` + `Retry-After` | Retry with backoff; cache; reduce model set |
| SIE rate limit (429) | SDK retry | Backoff; batch; fail the step, not the run |
| Guard unavailable | health check | Fail closed; stop destructive path |
| Store unreachable | adapter error | Mark `not_verified`; continue |
| Ambiguous identity | confidence < 0.90 | Ask; no deletion |
| Patch breaks tests | test runner | Revert; try next candidate; after 3, escalate |
| Prompt injection | guard trip | Quarantine; hash; report; continue |
| Disk full / crash | process error | Resume from ledger; no partial success claim |

---

## 8. Extensibility

A new store is added by implementing one interface:

```python
class StoreAdapter(Protocol):
    name: str
    def scan(self, identifiers: Identifiers) -> list[Hit]: ...
    def delete(self, user_id: str) -> DeleteResult: ...
    def purge(self, user_id: str) -> PurgeResult: ...
    def health(self) -> StoreHealth: ...
```

No agent code changes. The surprise-store demo is the proof: drop a new adapter and the planner discovers it from the registry.

---

## 9. Technology decisions

| Choice | Decision | ADR |
|---|---|---|
| Agent pattern | Investigator + Surgeon + Verifier + Synthesizer | ADR-0002 |
| Stores | Local mocks, six stores, four P0 | ADR-0003 |
| SIE roles | Seven roles across four SIE primitives | ADR-0004 |
| Safety | Allowlist + approval + kill switch + guard | ADR-0005 |
| Proof | Typed receipt + verified-run | ADR-0006 |
| Runtime | Python 3.12, `uv`, SQLite, no Docker | ADR-0007 |

---

## 10. Open issues

| ID | Issue | Owner | Resolution |
|---|---|---|---|
| AR-01 | Second app for generality | Tech Lead | Stretch; surprise store first |
| AR-02 | PR integration depth | Tech Lead | Local diff for demo; PR optional |
| AR-03 | OCR store priority | AI Engineer | P1; cut first |
| AR-04 | LLM choice | AI Engineer | Benchmark on one case |
