# 16 - Build Guide

**Document ID:** EP-BLD-016
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Tech Lead
**Reviewers:** AI Engineer, QA Lead
**Version date:** 2026-12-05

---

## 1. Purpose

This is the implementation blueprint: repository layout, module responsibilities, algorithms, agent prompts, and the exact order to build in. It exists so the build is execution, not design-by-improvisation.

If this document and the code disagree during the build, either the code is wrong or this document is stale. Fix one of them the same day.

---

## 2. Repository layout

```
erasureproof/
  pyproject.toml
  Makefile               # optional aliases for environments that have make
  config.yaml
  .env.example
  README.md
  docs/
  src/erasureproof/
    __init__.py
    cli.py                 # typer entry points: demo, case, ablation, mutate, verify, map, audit
    config.py              # pydantic settings, config hash, frontier model pin
    identity.py            # normalisation, resolution, confidence
    app.py                 # boot Oscar on SQLite; drive a real checkout request
    llm/
      client.py            # pinned frontier model, tool-call loop, token accounting, replay
      prompts.py           # planner / surgeon / synthesizer prompts, hashed
    sie/
      client.py            # retries, cache, ledger hooks
      capability.py        # GET /v1/models startup gate
      roles.py             # role -> model + primitive
      prompts.py           # extract labels, guard policy, rerank queries
    stores/
      base.py              # StoreAdapter protocol + dataclasses
      sqlite_store.py      # S1
      log_store.py         # S2
      csv_store.py         # S3
      outbox_store.py      # S4
      cache_store.py       # S5
      backup_store.py      # S6
      registry.py          # discovery; surprise store
    policy/
      allowlist.py
      destructive.py
      approval.py
      killswitch.py
      guard.py
      holds.py
    tools/
      server.py            # MCP server, schema validation, tools/list
      schemas.py           # pydantic input models for every tool
      handlers.py          # tool implementations
    agents/
      planner.py
      investigator.py
      surgeon.py
      verifier.py
      synthesizer.py
      orchestrator.py      # state machine, budgets, stop conditions
    proof/
      receipt.py           # pydantic model -> schema
      ledger.py
      audit.py             # hash chain
      fingerprint.py
      score.py
      report.py            # self-contained HTML report
      mutate.py            # reintroduce a bug; require the regression test to fail
    fixtures/
      seed.py
      gold.py              # write and hash eval/gold.jsonl
      alice.json
      bob.json
      carol.json
      dave.json
  tests/
    unit/
    contract/
    integration/           # includes the live Oscar checkout leak reproduction
    agent/
    cases/
  eval/
    gold.jsonl             # frozen ground truth, hash in the manifest
    gold.schema.json
  sandbox/
    fixture-snapshot/
    stores/                # generated, gitignored
  runs/                    # generated, gitignored
  verified-run/            # committed evidence
```

**Rule:** agents never import adapters directly. They call tools. This is what makes the audit log complete and the allowlist enforceable.

---

## 3. Dependencies

| Package | Use | Why not stdlib |
|---|---|---|
| `pydantic` | config, receipt, tool schemas | validation and JSON Schema export |
| `typer` | CLI | less boilerplate than argparse |
| `httpx` | SIE client | timeouts, retries, HTTP/2 |
| `pytest` | tests | fixtures, parametrisation |
| `mcp` | tool server | standard transport |
| `python-frontmatter` | not needed | - |
| `pyyaml` | config | human-editable |
| `jinja2` | receipt rendering (optional) | templates |
| `rich` | live stream | readable demo output |
| `unidiff` | diff validation | parse hunks safely |

Pin exact versions in `uv.lock`. No dependency without a named job.

---

## 4. Module specifications

### 4.1 `config.py`

- Loads `config.yaml` + env overrides.
- Validates against a pydantic model.
- Computes `config_hash = sha256(canonical_json(config))`.
- Exposes `models`, `policy`, `stores`, `case`, `llm`.
- Pins the frontier model (`provider`, `model`, `temperature`, `seed` where supported) and records the exact ID in the manifest.
- Allocates a per-case token budget and logs prompt and completion tokens per stage.
- Fails fast on a model ID not in `config.yaml`.

### 4.2 `identity.py`

```python
def normalize_email(raw: str) -> str: ...
def normalize_phone(raw: str) -> str: ...
def normalize_name(raw: str) -> str: ...

def resolve(user_id: int | None, email: str | None, fixture: Fixture) -> Resolution:
    """
    exact id -> confidence 1.0
    unique exact email -> 1.0
    name-only -> similarity < 0.90 for the Bob fixture
    conflicts -> raise IdentityConflict
    """
```

Name similarity uses token overlap plus SIE embeddings when enabled; the baseline uses `difflib.SequenceMatcher`. The Bob fixture is tuned so the baseline lands at ~0.62, below the threshold. This is not cheating: name-only matching should be uncertain.

### 4.3 `sie/client.py`

```python
class SIEClient:
    def __init__(self, config, ledger, cache_dir): ...
    def extract(self, text, schema, model=None) -> ExtractResult: ...
    def encode(self, texts, mode="dense", model=None) -> list[Vector]: ...
    def score(self, query, candidates, model=None) -> list[float]: ...
    def classify(self, text, labels, model=None) -> ClassifyResult: ...
    def guard(self, text) -> GuardResult: ...
    def ocr(self, path) -> ExtractResult: ...
```

Requirements:

- Content-addressed cache keyed by `sha256(model | primitive | canonical(input))`.
- `Retry-After` honoured on 503; exponential backoff on 429.
- Every call appends to the ledger with input/output hashes and latency.
- `strict` results rejected unless `finish_reason == "stop"`.
- Offline mode reads cassettes and never opens a socket.

### 4.4 `stores/base.py`

```python
@dataclass(frozen=True)
class Hit:
    store: str
    location: str
    snippet_hash: str
    kind: str
    confidence: float

@dataclass(frozen=True)
class ScanResult:
    store: str
    scanned: bool
    hits: list[Hit]
    degraded: bool = False
    error: str | None = None

class StoreAdapter(Protocol):
    name: str
    store_class: str
    priority: str
    def health(self) -> StoreHealth: ...
    def fingerprint(self) -> str: ...
    def scan(self, ids: Identifiers) -> ScanResult: ...
    def delete(self, user_id: int, approval: Approval) -> DeleteResult: ...
    def purge(self, user_id: int, mode: str, approval: Approval) -> PurgeResult: ...
```

Every adapter is tested by the same conformance suite. If an adapter needs a special case in the agent, the interface is wrong.

### 4.5 `policy/`

| Module | Function |
|---|---|
| `allowlist.py` | `is_allowed(path) -> bool`; normalises, resolves, rejects traversal |
| `destructive.py` | `validate_sql`, `validate_shell_text`, `validate_diff` |
| `approval.py` | mint/verify tokens bound to `sha256(action + target + diff)` |
| `killswitch.py` | `assert_writable()` reads env + file flag |
| `guard.py` | wraps SIE guard; fails closed |
| `holds.py` | `find_hold(user_id, store) -> Hold | None` |

`validate_sql` rejects `DELETE` or `UPDATE` without a `WHERE`, `DROP`, `TRUNCATE`, and multi-statement strings. `validate_shell_text` rejects `rm -rf`, `git reset --hard`, and force pushes. A rejected action is logged as `denied` with the exact payload hash; it is never silently dropped. The demo shows one denial on screen.

Idempotency is a policy property, not an afterthought: a second request for an already-absent user returns `already_absent`, writes nothing, and does not re-run destructive steps.

### 4.6 `tools/server.py`

- Registers the twelve tools with JSON Schema.
- Validates arguments **before** the handler runs.
- Wraps every handler in policy checks and ledger/audit writes.
- Returns the common envelope from [`12-interface-spec.md`](12-interface-spec.md).
- Has no shell tool and no generic HTTP tool.

### 4.7 `agents/`

| Agent | Input | Output | Tools | Key constraint |
|---|---|---|---|---|
| Planner | case, store map, evidence so far | next step | none (reads state) | budget + stop conditions |
| Investigator | step | evidence bundle | trace, scan, search, read | must call tools; no final answer schema |
| Surgeon | survivors + code candidates | patch + tests | search, read, apply, add_test | allowlist + approval |
| Verifier | applied diff | pass/fail per store | run_tests, scan, fingerprint | independent of Surgeon |
| Synthesizer | verified evidence | `DeletionReceipt` | none | cannot invent evidence |

### 4.8 `agents/orchestrator.py`

State machine:

```
INIT -> PLAN -> INVESTIGATE -> (PLAN | DELETE) -> SCAN -> (DONE | REPAIR)
REPAIR -> APPROVE -> APPLY -> TEST -> VERIFY -> (DONE | REPAIR | REVERT)
DONE -> SYNTHESIZE -> VERIFY_RECEIPT -> END
```

Transitions are explicit functions with guards. A transition that is not in this list is a bug.

### 4.9 `proof/`

| Module | Responsibility |
|---|---|
| `ledger.py` | append-only call records, parent links |
| `audit.py` | hash chain, `verify_chain()` |
| `fingerprint.py` | stable store hash (sorted keys, no timestamps) |
| `receipt.py` | pydantic model, `model_json_schema()` for the spec |
| `score.py` | all published numbers from artifacts |

### 4.10 `cli.py`

| Command | Behaviour |
|---|---|
| `ep demo` | full loop on the prepared fixture, interactive approval; no re-seed, no new order |
| `ep plan alice` | show the planner's store order and hypotheses without executing |
| `ep case alice` | one case, non-interactive with `--yes` for CI |
| `ep case bob --confirm bob.a@example.test` | resume after `needs_input` with a confirmation token; the token is audited |
| `ep app up` | boot Oscar on SQLite; print the base URL |
| `ep leak` | place one real guest order over HTTP as the target user and print the resulting log line |
| `ep gold` | freeze `eval/gold.jsonl` from the post-order fixture and record its hash |
| `ep warm` | pre-load every SIE role and record readiness |
| `ep mcp --list` | print the MCP tool surface and JSON Schemas |
| `ep mcp --serve` | serve the same tools over MCP to an external client (stdio by default; `--transport http` for a long-lived server) |
| `ep challenge` | seed a judge-supplied identifier and run the scan |
| `ep report` | render `verified-run/report.html` |
| `ep ablation` | both modes, writes `compare.json` |
| `ep mutate` | reintroduce each fixed bug; each regression test must fail |
| `ep verify` | offline re-derivation, exit code |
| `ep map` | store map |
| `ep audit` | audit summary |
| `ep fixture` | reseed stores |

`--offline` is mandatory for rehearsal and verify.

### 4.11 `app.py`: live runtime reproduction

The strongest proof that this is a real system, not a seeded fixture is to make the leak happen through the app's own request path.

```python
def boot_oscar(settings_module: str) -> subprocess.Popen: ...
def place_order_over_http(email: str, base_url: str) -> OrderResult: ...
def read_app_log() -> list[str]: ...
```

- `ep app up` starts `runserver` on SQLite with a minimal settings module, a fake payment backend, and a JSONL logging handler attached to `oscar.apps.communication` that writes to the S2 store. The process output is kept in `sandbox/stores/app.log`.
- `place_order_over_http` uses `requests.Session()` against the running server: add a product to the basket, complete the gateway **as a guest with Alice's email** (so `guest_email` is set), then the shipping address, shipping method, and payment steps with the CSRF token from each form. This is a real HTTP request to the real views.
- The order is placed, Oscar sends the confirmation, and `src/oscar/apps/communication/utils.py:133` writes `Sending email to <email>` at INFO. The assertion is that the raw email appears in the S2 store.
- The agent also finds a latent writer, `src/oscar/apps/checkout/views.py:87`, by searching the code for the email it recovered. It is not a survivor in this fixture, so the report lists it as a risk rather than a patch.
- `test_live_order_confirmation_does_not_log_email` fails before the patch and passes after it.
- If the full checkout is slow or brittle, the fallback is the same views over HTTP with the basket and address pre-seeded by `ep fixture`. It is still the real view code, not a copy. A Django test-client run is a last resort and is labelled `test_client` in the ledger, never called "live".

This turns "a seeded row" into "the app did it."

### 4.12 `llm/client.py`: frontier model with accounting

- One pinned model, temperature 0, seed where supported.
- Tool-call loop with a hard step budget.
- Records prompt and completion tokens per call and per stage; `K_diag` is the sum up to the first correct code line.
- Offline replay from recorded responses for `ep verify` and rehearsal.
- No API key means no live run; the capability gate fails before touching data.

---

## 5. Agent prompts

Prompts are short because the tools carry the work.

### 5.1 Planner

```
You are the planner for a deletion-repair agent.
Given the store map, the case, and evidence so far, choose exactly one next step.
You may not call tools. You may not delete. You may only choose from:
  inspect(store), delete(user), repair(survivors), verify(), stop(reason).
Prefer the store with no scan over re-scanning a clean store.
If identity confidence < 0.90, choose stop("needs_input").
Return JSON: {"step": "...", "target": "...", "why": "..."}.
```

### 5.2 Investigator

```
You are the investigator. You learn only by calling tools.
Call trace_user, then scan_store for each store the planner names.
For each hit, call search_code with the hit context and read_file on the top result.
Do not summarise into a final answer. Return the evidence bundle as tool results.
If a tool fails, record the failure; do not invent a result.
```

No structured output schema: this is deliberate (ADR-0002). The Investigator's "output" is the tool transcript.

### 5.3 Surgeon

```
You repair one survivor at a time.
Use search_code/read_file to find the writer. Propose the smallest diff that stops the write.
Add exactly one regression test that fails if the store retains the user.
Never delete a test, skip a test, or edit a path outside the allowlist.
If you cannot find a confident writer, return no patch and say why.
Return JSON: {"patches": [...], "tests": [...], "confidence": 0.0-1.0, "reason": "..."}.
```

### 5.4 Verifier

```
You verify. You do not trust the Surgeon.
Run the suite. Rescan every reachable store for every identifier.
Compare fingerprints before and after. Confirm no other user was deleted.
Return pass/fail per store with the numbers, or fail with the reason.
```

### 5.5 Synthesizer

```
You format verified evidence into a DeletionReceipt.
You have no tools. You may only use the evidence provided.
For every store, copy scanned/hits_before/hits_after/verified from the evidence.
List every unreachable store in not_verified with its reason.
Never set verified=true without a zero-hit rescan.
If evidence is missing a field, use null and add a note; do not guess.
```

---

## 6. Core algorithms

### 6.1 Registration and discovery

Two layers, so a dropped file is found without editing the agent:

```python
def discover_stores(config) -> list[StoreAdapter]:
    adapters = []
    # 1. declared stores: database, log, csv, outbox, cache, backup
    for name, spec in config.stores.items():
        cls = ADAPTERS[spec.adapter]
        adapters.append(cls.from_config(name, spec))
    # 2. discovered stores: any file under the watched inbound directory
    for path in glob(config.discovery.inbound, recursive=True):
        kind = classify_by_extension(path)   # json, jsonl, csv, log, txt, zip
        adapters.append(GenericFileAdapter(kind, path))
    return sorted(adapters, key=lambda a: (a.priority != "P0", a.name))
```

The planner receives `list_stores`, not a constant. Dropping `warehouse_export.json` into `sandbox/stores/inbound/` adds a store on the next run with **no code change**. The generic adapter reads, scans, redacts, and fingerprints JSON, JSONL, CSV, log, text, and zip files.

Discovery rules:

1. A declared store is `declared`.
2. A file in the inbound directory is `discovered` and is reported in the receipt with its hash.
3. A discovered store is never assumed clean. If it cannot be parsed, it is `not_verified`, not skipped.
4. Priority defaults to `P0` for discovered files that contain a match and `P1` otherwise, so a discovered survivor still counts toward the headline.

### 6.2 Scan

```
for each identifier:
  exact match -> confidence 1.0
  normalized match -> 0.95
  fuzzy (embedding) -> similarity, capped at 0.94
  extracted (GLiNER) -> model confidence
dedupe by location; keep max confidence
```

Hits below `0.50` are reported as `low_confidence` and never patched without review.

### 6.3 Trace survivor → code

1. Build a query from the store, the field, and a redacted snippet (`email`, `logger`, `writerow`).
2. `search_code` returns top-k candidates by dense + sparse retrieval.
3. Rerank with `Qwen3-Reranker` when SIE is on; `SequenceMatcher` when off.
4. Read the top file; confirm the field is written there.
5. Emit file, line, snippet hash, confidence.

**Stop rule:** confidence < 0.80 → no patch; report `unresolved` in the receipt.

### 6.4 Patch selection

For each survivor, generate up to three candidate patches:

| Pattern | Example fix |
|---|---|
| Logging identifier | log `user_id` hash instead of email |
| Export select `*` | select explicit non-PII columns; filter deleted |
| Copied field | anonymise on delete; keep order |
| Queue recipient | delete queued; record sent as retained |
| Cache key | delete key; add TTL; stop caching PII |
| Backup | schedule purge; record retention |

Score candidates by: minimal diff, testability, no schema change, no test weakening. Apply the highest; if tests fail, revert and try the next; after three, escalate.

### 6.5 Verification

```python
def verify(case, stores, ids, baseline) -> VerifyResult:
    assert run_tests() .passed
    for store in reachable(stores):
        result = store.scan(ids)
        assert result.hits == [] or store.priority == "P1" and store.retained
    assert control_user_untouched("dave")
    assert no_wrong_user_in(audit)
    return VerifyResult(...)
```

`assert` here is literal: the verifier raises, and the run cannot be marked `verified`.

---

## 7. Build order

Each step ends with a runnable command. Do not start the next step until the checkpoint passes.

| Step | Build | Checkpoint |
|---|---|---|
| 1 | `pyproject`, `config.yaml` (frontier pin), CLI entry points (optional `Makefile` aliases) | `uv run ep --help` |
| 2 | Fixture seed: users, basket, address, non-order stores + snapshot | `uv run ep fixture` twice, identical hashes |
| 3 | Boot Oscar, place one real guest order over HTTP, then freeze the gold set from the resulting state | the confirmation logger writes Alice's email at `communication/utils.py:133`; `checkout/views.py:87` is reported as a latent writer; `eval/gold.jsonl` hash is in the manifest |
| 4 | `stores/base.py` + SQLite adapter | `pytest tests/contract -k sqlite` |
| 5 | Log adapter over the real app log from step 3 | integration test I-02 |
| 6 | CSV + outbox adapters | I-03, I-04 |
| 7 | Policy: allowlist, destructive rules, kill switch, idempotency | U-04, U-05, A-08, A-10 |
| 8 | Ledger, audit, fingerprints | U-08 |
| 9 | Frontier LLM client with token accounting and offline replay | `K_diag` recorded per stage |
| 10 | MCP server + pydantic schemas | `uv run ep mcp --list` shows twelve tools |
| 11 | `ep mcp --serve` and an external-client smoke test | a second process calls `scan_store` over MCP |
| 12 | SIE client with cache + offline cassettes | one live call, one replay |
| 13 | Capability gate + `ep warm` + model tiers | a missing critical model fails at startup |
| 14 | Planner + Investigator | A-01 |
| 15 | Surgeon + Verifier on the live leak | the leak patch turns the test green; mutation turns it red |
| 16 | Alice case | 4 → 0 |
| 17 | Approval token flow | C-02 |
| 18 | Receipt + Synthesizer | U-07 |
| 19 | Bob | A-04 |
| 20 | Carol guard + hold | A-07, C-03 |
| 21 | Ablation + token metric | `compare.json` with occurrence recall, post-repair survivors, and `K_diag` |
| 22 | Mutation proof | `uv run ep mutate` fails every mutated test |
| 23 | `score.py` + `verify` | offline PASS |
| 24 | HTML report | `report.html` opens offline, matches verify |
| 25 | `ep challenge` + demo-time perturbation | a new identifier and a renamed column still run end to end |
| 26 | Second-run idempotency | `already_absent`, zero writes |
| 27 | Demo polish + fallback recording | rehearsal ×2 |

Steps 1-8 are deliberately test-first: the adapters and policy are where silent wrongness lives.

---

## 8. Test-first list

Write these before the corresponding implementation:

| Test | Before building |
|---|---|
| `test_fixture_is_deterministic` | step 2 |
| `test_order_confirmation_does_not_log_email` | step 3 |
| `test_adapter_conformance` | step 4 |
| `test_allowlist_rejects_escape` | step 7 |
| `test_delete_without_where_rejected` | step 7 |
| `test_destructive_shell_rejected` | step 7 |
| `test_second_run_is_noop` | step 7 |
| `test_kill_switch` | step 7 |
| `test_audit_chain_detects_edit` | step 8 |
| `test_mcp_external_client` | step 11 |
| `test_investigator_must_call_tools` | step 14 |
| `test_synthesizer_has_no_tools` | step 18 |
| `test_ambiguous_identity_refuses` | step 19 |
| `test_confirmation_token_required` | step 19 |
| `test_injection_quarantined` | step 20 |
| `test_receipt_has_no_raw_pii` | step 18 |
| `test_mutation_catches_reintroduced_leak` | step 22 |
| `test_verify_fails_on_tampered_artifact` | step 23 |

---

## 9. Performance tactics

| Problem | Tactic |
|---|---|
| Many SIE calls | batch encode; cache by content hash |
| Cold starts | pre-warm at start; keep a warm set for demo |
| Repeated code search | cache file chunks + embeddings |
| Slow tests | mark case tests; run unit/contract on every change |
| Large repo | path globs + top-k; never read the whole tree |
| Long prompt | tools carry context; prompts stay under ~300 tokens |

Target: under 10 minutes per case on the demo machine, with the ledger proving where time went.

### 9.1 Model tiers for the demo

Six models on a cold serverless pool is a reliability risk, not a feature. Tier them:

| Tier | Roles | Demo treatment |
|---|---|---|
| Critical | PII extract, `BAAI/bge-m3` encode, reranker, guard | live, pre-warmed, cached, with a recorded fallback |
| Supporting | GLiClass classification | live if warm, otherwise replayed and labelled |
| Optional | PaddleOCR on the scanned ticket | replayed cassette; the store is P1 |

Rule: the live critical path uses at most four models. Every replayed call is labelled `replayed` in the ledger, so the receipt never implies a live call that did not happen. `ep warm` records a readiness timestamp per role, and the demo refuses to start if a critical role is not ready.

### 9.2 If the clock is short

The minimum winning slice, in order:

1. A real order over HTTP makes Oscar's own logger write the email at `communication/utils.py:133`.
2. Alice is found in four P0 stores (six declared); the naive delete leaves the four P0 stores dirty.
3. One survivor is traced to code, patched, and covered by a test that fails on mutation.
4. The other three survivors are repaired with the same loop or reported as `unresolved`.
5. `uv run ep verify` recomputes 4 → 0 offline.
6. Bob refuses; one destructive action is blocked; S6 is `not_verified`.
7. The ablation prints occurrence recall and post-repair survivors for both arms, whatever they are.

That is a complete Track 2 submission. Carol, OCR, the surprise store, the HTML report, and the video are upgrades, not prerequisites.

---

## 10. Implementation traps

| Trap | Symptom | Avoid |
|---|---|---|
| Letting the model choose paths | writes outside allowlist | server-side allowlist, deny by default |
| Trusting `strict` without `finish_reason` | malformed JSON accepted | reject non-`stop` |
| Counting a skipped store as clean | false 0 | `not_verified` is mandatory |
| Verifier reusing Surgeon's state | false pass | fresh scan + fresh test run |
| Patching the test to pass | green but leaky | test-deletion detector |
| Logging raw PII in the ledger | leak in public repo | hash + location only |
| Hardcoding store names in the planner | surprise store fails | `list_stores` |
| Editing a saved run | unverifiable claim | runs immutable; new run = new dir |
| Treating a hold as an error | accidental deletion | hold is a first-class result |
| Approving by prompt text | injection bypass | out-of-band operator token |

---

## 11. Definition of a buildable increment

An increment is buildable when:

- its acceptance test exists and fails for the right reason;
- its tool schema is frozen;
- its path is in the allowlist;
- its fixture exists;
- its failure mode is written down;
- it produces an artifact the receipt can cite.

Anything else is a spike, and spikes are time-boxed to one hour.

---

## 12. Done in code

```python
# the whole product, in one sentence of orchestration
evidence = investigate(case, tools)
survivors = delete_and_scan(case, tools)
repairs = repair(survivors, tools, policy)
assert verify(case, tools)          # raises on any doubt
receipt = synthesize(evidence, repairs, verify_result)
assert verify_receipt(receipt)      # schema + hashes + no raw PII
```

If the orchestration grows much beyond this, the design has drifted.
