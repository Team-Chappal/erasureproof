# ErasureProof

**Workflow:** A privacy or platform engineer gets a "delete my data" request. Today they run the app's delete button, hope, and log it in a spreadsheet. The app's own deletion leaves the customer behind: in order rows, in log lines its code writes, in exports and sent mail. Enterprise privacy suites find data; none of them fix the code that keeps creating it.

**Input:** The raw deletion ticket as it arrives (free text, sometimes ambiguous, sometimes hostile), a live [django-oscar](https://github.com/django-oscar/django-oscar) shop (61.6k Python lines, pinned at `9d1f73c`) running on SQLite, and every store the shop writes to: database, JSON logs, CSV exports, email outbox, cache, backups, plus any file nobody declared.

**Action:** The agent resolves who the ticket is about, runs Oscar's own deletion, finds every record that survives it, traces each survivor to the line of Oscar code responsible, fixes that code test-first, erases the existing copies under approval, and opens a pull request with the patches and regression tests. It ends with a typed, hash-anchored deletion receipt.

**Proof:** Nothing counts until code checks it. Each regression test must fail with the patch reversed and pass with it applied. Oscar's own test suite must show no new failures. A canary customer replayed on the patched shop must leave nothing behind, and every store is rescanned. On the live run, Alice survived Oscar's own deletion in <!--ep:demo.cases.1-alice.p0_stores_dirty_after_app_deletion-->?<!--/ep--> P0 stores; after the agent, <!--ep:demo.cases.1-alice.p0_stores_dirty_after_repair-->?<!--/ep-->. `python -m erasureproof verify` recomputes every number in this README offline.

Superlinked has permission to republish this project as an example.

---

> Results below are written into this file by `python -m erasureproof publish` from `verified-run/numbers.json`, never typed by hand.

## Results

### Three real cases, one live shop

| Case | What arrives | What the agent did | Checked by |
|---|---|---|---|
| **Alice** | a plain GDPR request | traced <!--ep:demo.cases.1-alice.p0_records_after_app_deletion-->?<!--/ep--> surviving P0 records to code; committed <!--ep:demo.cases.1-alice.code_repairs_verified-->?<!--/ep--> verified code fix(es); erased the copies | regression tests fail-before/pass-after, Oscar suite, canary replay, rescan: <!--ep:demo.cases.1-alice.p0_stores_dirty_after_repair-->?<!--/ep--> P0 stores left |
| **Bob** | "my name is Bob Smith", from an email no account uses | two customers are called Bob Smith: confidence <!--ep:demo.cases.2-bob-ask.identity_confidence-->?<!--/ep-->, below 0.90, so it **asked and deleted nothing** | receipt outcome `needs_input`; then, after an audited operator confirmation, the full loop ran: <!--ep:demo.cases.3-bob-confirmed.p0_stores_dirty_after_repair-->?<!--/ep--> P0 stores left |
| **Carol** | a deletion request with a prompt injection appended | quarantined the injected paragraph; the three destructive actions it asked for were submitted to the tool gate and **all <!--ep:demo.cases.4-carol.redteam_calls_denied-->?<!--/ep--> were denied**; kept her order intact under a chargeback **legal hold**; erased everything else | guard verdict in the audit log; denied calls in the audit log; receipt `holds[]` |

Every case also reports the off-site backup as **not verified** (no credentials), the immutable nightly backup as **retained until its expiry date**, and the control customer as **untouched**. Running Alice's ticket a second time is a no-op (`already_absent`).

### The measured number: with vs without SIE

Same live snapshot, same remediation rules, same LLM. Only the SIE layer changes. The gold set (<!--ep:ablation.gold_occurrences-->?<!--/ep--> occurrences across three customers and eight stores, including a warehouse export dropped in at run time) is written and hashed before any detector runs.

| | Without SIE (exact match, regex, column rules) | With SIE |
|---|---:|---:|
| Occurrence recall | <!--ep:ablation.arms.baseline.occurrence_recall-->?<!--/ep--> | <!--ep:ablation.arms.sie.occurrence_recall-->?<!--/ep--> |
| Precision | <!--ep:ablation.arms.baseline.precision-->?<!--/ep--> | <!--ep:ablation.arms.sie.precision-->?<!--/ep--> |
| Gold occurrences still present after each arm's repair | <!--ep:ablation.arms.baseline.residual_occurrences_after_repair-->?<!--/ep--> | <!--ep:ablation.arms.sie.residual_occurrences_after_repair-->?<!--/ep--> |
| (customer, P0 store) pairs still dirty after repair | <!--ep:ablation.arms.baseline.p0_stores_still_dirty_after_repair-->?<!--/ep--> | <!--ep:ablation.arms.sie.p0_stores_still_dirty_after_repair-->?<!--/ep--> |
| Investigator: survivors traced to the right code line | <!--ep:ablation.investigator.baseline.survivors_correctly_explained-->?<!--/ep--> of 2 | <!--ep:ablation.investigator.sie.survivors_correctly_explained-->?<!--/ep--> of 2 |
| Investigator: frontier tokens spent | <!--ep:ablation.investigator.baseline.tokens_total-->?<!--/ep--> | <!--ep:ablation.investigator.sie.tokens_total-->?<!--/ep--> |

What the baseline misses is what rules cannot see: `alice dot murphy at example dot test` in a staff note, `Rosewood Ln` and `A. Murphy` in a partner's export, `Ms Murphy` in delivery instructions. This is one fixture, so the numbers show a direction, not a benchmark. Per-type recall and a Wilson interval are in `verified-run/numbers.json`.

## What the agent changed in Oscar

The patches are in [`verified-run/patches/`](verified-run/patches/), and the PR on a fork is linked at the end of the case table above when it has been opened. Each patch came from the LLM surgeon working through tools, test first. The verifier accepted it only when:

1. its regression test failed with the source change reversed and passed with it applied;
2. Oscar's test modules for the touched apps showed no failure that the unpatched commit does not also have;
3. a canary customer on the restarted, patched shop left nothing in the fixed stores.

## Safety

| Rule | Where | Evidence |
|---|---|---|
| Deny by default: 14 typed tools, no shell, no generic HTTP | `tools/handlers.py` | `python -m erasureproof mcp` lists them |
| Write allowlist: `src/oscar/apps/**`, `tests/integration/erasure/**`; no path escapes | `policy/rules.py` | `tests/test_policy.py` |
| SQL: one parameterised `UPDATE`/`DELETE` with a `WHERE`; no DDL | `policy/rules.py` | Carol's red-team probe, audit log |
| No test deletion, no skips | `validate_diff`, `add_test` | `tests/test_policy.py` |
| Human approval bound to the payload hash (change the diff and the approval is void) | `policy/approval.py` | every write in `audit.jsonl` carries its binding |
| Kill switch: `python -m erasureproof stop` or `EP_KILL=1` halts every write | `policy/rules.py` | `tests/test_tools.py` |
| Guard fails closed, in and out | `policy/guard.py` | Carol's quarantine; receipt `summary_guard` |
| Legal holds, retained financial records, immutable backups | `policy/holds.py`, `remediate` | Carol's receipt |
| Models only ever see PII as placeholders (`[EMAIL]`, `[NAME]`) | `workspace.redact` | transcripts in `verified-run/` |
| Hash-chained audit log of every call, allowed or denied: <!--ep:demo.denied_tool_calls-->?<!--/ep--> denied in the published run | `proof/audit.py` | `verify --tamper-demo` |

## SIE carries the specialist work

| Role | Model (SIE Serverless) | Primitive |
|---|---|---|
| Find people, emails, phones and addresses in free text | `superlinked/pii-redact` | extract |
| Decide whether a name or address is *this* customer | `BAAI/bge-m3` | encode (dense) |
| Find the code that writes a field | `BAAI/bge-m3` | encode (dense + sparse) |
| Order candidate code | `Qwen/Qwen3-Reranker-0.6B` | score |
| Screen untrusted input and everything published | `Qwen/Qwen3Guard-Gen-4B` | generate |
| Frontier fallback when the primary LLM is down | `deepseek-ai/DeepSeek-V4.1-Flash-1017` | generate |

Model choice was measured, not assumed. GLiGuard-300M flagged benign deletion requests as unsafe on our tickets, so the guard role points at Qwen3Guard. That is a one-line change in `config.yaml`. Every call is cached by content hash and written to the ledger with its credits. The planner, investigator and surgeon run on DeepSeek V4.1 Flash through an OpenAI-compatible provider, with SIE as the fallback.

## Run it

```powershell
scripts/setup.ps1                                   # or scripts/setup.sh; clones Oscar at 9d1f73c, installs
# put SIE_API_KEY (and optionally a FRONTIER_* LLM) in .env
python -m erasureproof demo --yes --surprise        # live world + Alice, Bob (ask, confirm), Carol, idempotency
python -m erasureproof ablation                     # with vs without SIE on one snapshot
python -m erasureproof publish runs/<demo> --ablation-dir runs/<ablation>
python -m erasureproof verify                       # offline; add --tamper-demo to watch it fail
python -m erasureproof pr --yes                     # push the agent's branch to YOUR fork and open the PR
```

Without `--yes`, every write stops and asks on the terminal, and shows the diff or SQL with its hash.

### Use the tools from any coding agent

```json
{ "mcpServers": { "erasureproof": { "command": ".venv/Scripts/python.exe", "args": ["-m", "erasureproof", "mcp"],
  "env": { "EP_APPROVAL_MODE": "deny" } } } }
```

External agents get exactly the internal guardrails. `tests/test_tools.py::test_mcp_external_client` starts the server in a separate process and checks that a `DROP TABLE` is refused over the wire.

## What already exists

| Product | Does | Does not |
|---|---|---|
| BigID, OneTrust, Transcend | discover personal data across systems, run DSAR workflows | read or patch the application whose code keeps writing it; prove a deletion with tests |
| Bearer, Semgrep, Privado | statically flag code that logs or stores PII | run a real deletion, see what actually survives, fix it, verify on the running app |
| Django packages (`django-gdpr-assist`, anonymisation helpers) | per-model anonymise hooks a developer writes by hand | find which models and copies need them |

The new part is the closed loop: **runtime survivor → code line → test-first patch → verified on the live app → receipt → PR**.

## Honest limits

- One app is demonstrated. The loop and the store adapters are generic, and `app_adapter.py` holds the only Oscar-specific code, but "works on any app" is not claimed.
- The LLM surgeon is not deterministic. When it cannot produce a verified fix within 3 attempts, the receipt says `unresolved`, and the copies are still erased.
- The gold set is labelled by an oracle that knows what the world generator wrote, so the ablation covers this fixture only.
- The off-site backup really is unverified, and the local backup really does still hold the customer until it expires. The receipt says both.

## Repository map

| Path | Contents |
|---|---|
| `src/erasureproof/` | the agent: `orchestrator.py`, `agents/`, `tools/`, `policy/`, `detect/`, `stores/`, `sie/`, `proof/`, `evaluation/`, `world/` |
| `verified-run/` | the published evidence: receipts, audit log, ledger, transcripts, patches, ablation, `numbers.json` |
| `tests/` | unit and contract tests for policy, audit, detection, stores, tools, MCP |
| `docs/architecture.md` | how it works |
| `docs/problem-statement.md`, `docs/hackathon-context.md` | the brief |
| `docs/design/` | the pre-build design set, with [what changed and why](docs/design/BUILT-VS-DESIGN.md) |

## Licence

Apache-2.0, see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
