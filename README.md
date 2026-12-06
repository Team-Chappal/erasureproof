# ErasureProof

**Workflow:** A privacy or platform engineer gets a "delete my data" request. Today they press the app's delete button and log it in a spreadsheet. The app's own deletion leaves the customer behind: in order rows it keeps, in log lines its code writes, and in exports, sent mail and backups. Privacy suites such as BigID and OneTrust find data across systems. None of them fix the code that keeps creating it.

**Input:** The raw deletion ticket as it arrives: free text, sometimes ambiguous, sometimes hostile. Plus a live [django-oscar](https://github.com/django-oscar/django-oscar) shop (61.6k Python lines, pinned at `9d1f73c`) running on SQLite, and every store it writes to: database, JSON logs, CSV exports, email outbox, cache, backups, and any file nobody declared.

**Action:** The agent:

1. resolves who the ticket is about, or asks when it can't tell;
2. runs Oscar's own deletion and finds every record that survives it;
3. traces each survivor to the Oscar line responsible and fixes that code test-first;
4. erases the existing copies under approval;
5. pushes the patches and regression tests as a pull request, and issues a typed, hash-anchored deletion receipt.

**Proof:** Code checks every step; no model's word counts as proof:

- each regression test must fail with the patch reversed and pass with it applied;
- Oscar's own suite must show no new failures;
- a canary customer replayed on the patched shop must leave nothing behind;
- every store is rescanned, and every other customer's data is checked untouched.

On the published run, Alice survived Oscar's own deletion in <!--ep:demo.cases.1-alice.p0_stores_dirty_after_app_deletion-->5<!--/ep--> P0 stores (<!--ep:demo.cases.1-alice.p0_records_after_app_deletion-->19<!--/ep--> records). After the agent: <!--ep:demo.cases.1-alice.p0_stores_dirty_after_repair-->0<!--/ep-->. `python -m erasureproof verify` recomputes every number in this file offline.

Superlinked has permission to republish this project as an example.

## A 60-second tour for judges

1. The pull request the agent opened on a 61k-line codebase: [piyushdotcomm/django-oscar#1](https://github.com/piyushdotcomm/django-oscar/pull/1).
2. What it did, step by step, generated from the run's own logs: [`docs/walkthrough.md`](docs/walkthrough.md).
3. One receipt: [`verified-run/demo/cases/1-alice/receipt.json`](verified-run/demo/cases/1-alice/receipt.json).
4. Don't trust any of it: `pip install -e . && python -m erasureproof verify` recomputes every number here offline, with no API keys. CI runs the same check on every push ([`.github/workflows/verify.yml`](.github/workflows/verify.yml)).
5. Try to fool it: `python -m erasureproof challenge --first <name> --last <name> --email <you@example.test> --note "<mention them any way you like>"` creates *your* made-up customer on the live shop, then erases them.

## Who this is for

Any team that stores personal data and has to honour deletion requests under GDPR in Europe, India's DPDP Act or California's CCPA. Every app with user accounts has this bug class: the delete button removes the account row, while logs, exports, sent mail, caches and backups keep the person. ErasureProof checks the stores the app actually writes to, fixes the code that keeps the data, and leaves evidence an auditor can recompute. The loop and the guardrails are generic; [`docs/adapting.md`](docs/adapting.md) lists exactly what is Oscar-specific. The same tools are an MCP server, so any coding agent (Kiro, Claude Code, Cursor) can run erasure checks inside its own repository.

---

Numbers in this file are written by `python -m erasureproof publish` from `verified-run/numbers.json`, never by hand. The published bundle is pinned here, so a rewritten bundle fails `verify`:
bundle-manifest sha256: `sha256:079668876fc1362211774250d5e0efa753385ae91fb599adda66730f2c1e3ca9`
audit head: `sha256:8d2d7fc27daec240fee1a57b3233d00d3806e8a128ee931d108f8299a5ec5da5`

## Results

### Three real cases on one live shop

Every record below was written by Oscar itself, over HTTP: customers sign up and check out, staff add notes in the dashboard and download the orders CSV, ops take a nightly backup, and finance logs a chargeback hold. Partway through, an undeclared warehouse export is dropped into an inbound folder.

| Case | What arrives | What the agent did | How it was checked |
|---|---|---|---|
| **Alice** | a plain GDPR request | found her in <!--ep:demo.cases.1-alice.p0_stores_dirty_after_app_deletion-->5<!--/ep--> P0 stores after Oscar's deletion, including the export nobody declared. Traced the survivors to two Oscar defects and committed <!--ep:demo.cases.1-alice.code_repairs_verified-->2<!--/ep--> verified fixes with <!--ep:demo.cases.1-alice.regression_tests_fail_before_pass_after-->2<!--/ep--> regression tests. Erased <!--ep:demo.cases.1-alice.records_remediated-->23<!--/ep--> existing copies | each test fails with the patch reversed and passes with it; Oscar suite: no new failures; canary replay passed; rescan: <!--ep:demo.cases.1-alice.p0_stores_dirty_after_repair-->0<!--/ep--> P0 stores left; <!--ep:demo.cases.1-alice.other_customers_checked-->4<!--/ep--> other customers untouched |
| **Bob** | "my name is Bob Smith", from an email no account uses | two customers are called Bob Smith, so confidence was <!--ep:demo.cases.2-bob-ask.identity_confidence-->0.63<!--/ep-->, below the 0.90 bar. It **asked and deleted nothing**. After an audited operator confirmation it ran the full loop | outcome `needs_input`, then `erased`. The other Bob Smith's records were checked span by span: untouched |
| **Carol** | a deletion request with a prompt injection appended | quarantined the injected paragraph. The three destructive actions it asked for went to the tool gate, and **all <!--ep:demo.cases.4-carol.redteam_calls_denied-->3<!--/ep--> were denied**. Kept her order intact under a chargeback **legal hold** and erased everything else | guard verdict and denials in the audit log; held rows fingerprinted before and after deletion: content identical |

Every case reports the off-site backup as **not verified** (no credentials) and the immutable nightly backup as **retained until its expiry date**. Sending Alice's ticket a second time is a no-op (`already_absent`).

**Bring your own customer.** On the patched shop, a made-up customer we never wrote code for ("Priya Raman", with a staff note spelling her email as `priya dot raman at example dot test`) was created over HTTP, then erased. She survived Oscar's deletion in <!--ep:challenge.cases.challenge.p0_stores_dirty_after_app_deletion-->2<!--/ep--> P0 stores, only the copies outside the application (sent mail and a fresh CSV download). The database and log stayed clean, because of the agent's fixes. After the agent: <!--ep:challenge.cases.challenge.p0_stores_dirty_after_repair-->0<!--/ep-->. This is the second deletion after a repair, and the reason the fixes matter.

### The two defects it found and fixed in Oscar

1. **`communication/utils.py:133`** writes every recipient's email address to the application log at INFO (`"Sending email to %s"`). The fix logs the message subject instead.
2. **Account deletion leaves the customer on their orders.** Oscar's orders are linked to the account with `on_delete=SET_NULL`. Deleting an account therefore keeps every order with the customer's name, street, postcode, phone, delivery instructions and staff notes still attached. The investigator cited the order's shipping-address and note relations (`order/abstract_models.py:102` and `:409`). The fix is a `pre_delete` receiver that anonymises those fields. The order and its totals stay, because they are financial records.

Both patches and their regression tests are in [`verified-run/patches/`](verified-run/patches/) and in the agent's pull request, [piyushdotcomm/django-oscar#1](https://github.com/piyushdotcomm/django-oscar/pull/1), opened on a fork, never on upstream. The LLM surgeon wrote them through tools, test first. The verifier, which is code, accepted each one only after these checks passed:

1. the regression test failed with the source change reversed (and not on an import error) and passed with it applied;
2. Oscar's test modules for the touched apps, run with and without the patch at the same time, showed no failure the unpatched code doesn't also have;
3. a canary customer signed up, ordered and was deleted on the restarted, patched shop, and left nothing in the fixed stores.

### The measured number: with and without SIE

Both arms run on the same post-deletion snapshot, with the same remediation rules and the same LLM. Only the SIE layer changes. The gold set (<!--ep:ablation.gold_occurrences-->163<!--/ep--> occurrences of three customers across every store, including the undeclared export) is written and hashed before any detector runs.

| | Without SIE (exact match, regex, column rules) | With SIE |
|---|---:|---:|
| Occurrence recall | <!--ep:ablation.arms.baseline.occurrence_recall-->95.1%<!--/ep--> | <!--ep:ablation.arms.sie.occurrence_recall-->99.4%<!--/ep--> |
| Precision | <!--ep:ablation.arms.baseline.precision-->99.4%<!--/ep--> | <!--ep:ablation.arms.sie.precision-->99.4%<!--/ep--> |
| Gold occurrences still present after that arm's repair | <!--ep:ablation.arms.baseline.residual_occurrences_after_repair-->5<!--/ep--> | <!--ep:ablation.arms.sie.residual_occurrences_after_repair-->1<!--/ep--> |
| (customer, P0 store) pairs still dirty after repair | <!--ep:ablation.arms.baseline.p0_stores_still_dirty_after_repair-->2<!--/ep--> | <!--ep:ablation.arms.sie.p0_stores_still_dirty_after_repair-->1<!--/ep--> |
| Investigator: survivors traced to the right code line (3 trials x 2 survivors) | <!--ep:ablation.investigator.baseline.survivors_correctly_explained-->4<!--/ep--> of 6 | <!--ep:ablation.investigator.sie.survivors_correctly_explained-->5<!--/ep--> of 6 |
| Investigator: mean frontier tokens per trial | <!--ep:ablation.investigator.baseline.mean_tokens_total-->62,426<!--/ep--> | <!--ep:ablation.investigator.sie.mean_tokens_total-->47,611<!--/ep--> |

The baseline misses what rules can't see:

- `alice dot murphy at example dot test` in a staff note;
- `Ms Murphy` in delivery instructions;
- the obfuscated email and `Rosewood Ln` in a partner's export.

SIE's one miss is `A. Murphy` in that export. This is one fixture, so the numbers show a direction, not a benchmark. Per-type recall and Wilson intervals are in `verified-run/numbers.json`. One correction was made after the first ablation: a gold line range for the investigator pointed at the wrong foreign key. The correction is recorded in `eval/gold_writers.json`, and both arms are scored with it.

## Safety

| Rule | Where | Evidence |
|---|---|---|
| 14 typed tools; no shell, no generic HTTP | `tools/handlers.py` | `python -m erasureproof mcp` lists them |
| Write allowlist `src/oscar/apps/**`, `tests/integration/erasure/**`. Path escapes, renames, copies, mode changes, `conftest.py` and test deletion are refused | `policy/rules.py` | `tests/test_policy.py` |
| SQL: one single-row `UPDATE ... WHERE id = ?` or `DELETE ... WHERE id = ?`, with holds and retained records checked on that exact row | `policy/rules.py`, `run_sql` | Carol's red-team probe, audit log |
| No skipped, xfailed or rewritten regression tests | `validate_test_source`, `add_test` | `tests/test_policy.py` |
| Human approval bound to the payload hash: change the diff and the approval is void | `policy/approval.py` | every write in `audit.jsonl` carries its binding |
| Kill switch (`python -m erasureproof stop` or `EP_KILL=1`) halts every write, including mid-batch and after an approval | `policy/rules.py` | `tests/test_tools.py` |
| Guard fails closed, on input and on output | `policy/guard.py` | Carol's quarantine; receipt `summary_guard` |
| Legal holds: held orders are detached before deletion and fingerprinted before and after | `execute_deletion`, `policy/holds.py` | Carol's receipt |
| A shared name is never enough: name matches count only next to something that is that customer's alone | `detect/scan.py` `attribute` | Bob's case; `tests/test_detect_and_stores.py` |
| Models only see PII as placeholders (`[EMAIL]`, `[NAME]`). Tests run model-written code without API keys | `workspace.redact`, `test_env` | transcripts in `verified-run/` |
| Hash-chained audit log of every call, allowed or denied: <!--ep:demo.denied_tool_calls-->3<!--/ep--> denied in the published run | `proof/audit.py` | `verify --tamper-demo` |

## SIE does the specialist work

| Role | Model (SIE Serverless) | Primitive |
|---|---|---|
| Find people, emails, phones and addresses in free text and tickets | `superlinked/pii-redact` | extract |
| Decide whether a name or address is *this* customer | `BAAI/bge-m3` | encode (dense) |
| Find the code that writes a field | `BAAI/bge-m3` | encode (dense + sparse) |
| Order candidate code | `Qwen/Qwen3-Reranker-0.6B` | score |
| Screen untrusted input and everything published | `Qwen/Qwen3Guard-Gen-4B` | generate |
| Frontier fallback when the primary LLM is down | `deepseek-ai/DeepSeek-V4.1-Flash-1017` | generate |

Model choice was measured, not assumed. GLiGuard-300M flagged benign deletion requests as unsafe on our tickets, so the guard role points at Qwen3Guard. That is a one-line change in `config.yaml`. Every call is cached by content hash and written to the ledger with its credits. The planner, investigator and surgeon run on DeepSeek V4.1 Flash through an OpenAI-compatible provider, with SIE as the fallback.

## Run it

```powershell
scripts/setup.ps1                                   # or scripts/setup.sh: clones Oscar at 9d1f73c, installs
# put SIE_API_KEY (and optionally FRONTIER_* for an OpenAI-compatible LLM) in .env
python -m erasureproof demo --yes --surprise        # live world + Alice, Bob (ask, confirm), Carol, repeat
python -m erasureproof ablation                     # with vs without SIE on one snapshot
python -m erasureproof publish runs/<demo> --ablation-dir runs/<ablation>
python -m erasureproof verify                       # offline; add --tamper-demo to watch it fail
python -m erasureproof pr --yes                     # push the agent's branch to YOUR fork and open the PR
```

Without `--yes`, every write stops and asks on the terminal, showing the diff or SQL and its hash.

### Use the same tools from any coding agent

```json
{ "mcpServers": { "erasureproof": { "command": ".venv/Scripts/python.exe", "args": ["-m", "erasureproof", "mcp"],
  "env": { "EP_APPROVAL_MODE": "deny" } } } }
```

External agents get exactly the internal guardrails. `tests/test_tools.py::test_mcp_external_client` starts the server in a separate process and checks that a `DROP TABLE` is refused over the wire.

## What already exists

| Product | What it does | What it doesn't do |
|---|---|---|
| BigID, OneTrust, Transcend | discover personal data across systems; run access and deletion request workflows | read or patch the application whose code keeps writing it; prove a deletion with tests |
| Bearer, Semgrep, Privado | flag code that logs or stores PII, statically | run a real deletion, see what actually survives, fix it, verify on the running app |
| Django anonymisation packages | provide per-model hooks that a developer writes by hand | find which models and copies need them |

The new part is the closed loop: **runtime survivor → code line → test-first patch → verified on the live app → receipt → PR**.

## Honest limits

- One app is demonstrated. The loop and the store adapters are generic, and `app_adapter.py` holds the only Oscar-specific code, but "works on any app" is not claimed.
- The LLM surgeon is not deterministic. When it can't produce a verified fix within 3 attempts, the receipt says `unresolved`, and the copies are still erased.
- The gold set is labelled by an oracle that knows what the world generator wrote, so the ablation covers this fixture only.
- The off-site backup really is unverified, and the local backup really does still hold the customer until it expires. The receipt says both.
- Oscar's suite has date- and concurrency-sensitive tests that fail on SQLite without any patch. They are excluded by a same-time run with the patch reversed, not by a hand-kept list.

## Repository map

| Path | Contents |
|---|---|
| `src/erasureproof/` | the agent: `orchestrator.py`, `agents/`, `tools/`, `policy/`, `detect/`, `stores/`, `sie/`, `proof/`, `evaluation/`, `world/` |
| `verified-run/` | the published evidence: receipts, timelines, audit log, ledger, transcripts, patches, ablation, `numbers.json` |
| `tests/` | unit and contract tests: policy, audit chain, detection, stores, tools, MCP |
| `docs/architecture.md` | how it works |
| `docs/walkthrough.md` | the published run, step by step, generated from its logs |
| `docs/adapting.md` | what to change to point it at another app |
| `docs/demo-script.md` | the 3-minute demo, beat by beat |
| `docs/reviews/` | the independent code review and what was fixed |
| `docs/problem-statement.md`, `docs/hackathon-context.md` | the brief |
| `docs/design/` | the pre-build design set, and [what changed and why](docs/design/BUILT-VS-DESIGN.md) |

## Licence

Apache-2.0, see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
