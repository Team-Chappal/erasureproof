# ErasureProof

**A coding agent that proves a deleted customer is really gone.** It runs an app's own "delete my account", finds every copy of the customer that survives, traces each copy to the line of code that keeps it, fixes that code test-first, erases the existing copies, and opens a pull request with a receipt anyone can re-check offline.

[![verify](https://github.com/Team-Chappal/erasureproof/actions/workflows/verify.yml/badge.svg)](https://github.com/Team-Chappal/erasureproof/actions/workflows/verify.yml)
[![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-blue)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue)](pyproject.toml)
[![Built on Superlinked SIE](https://img.shields.io/badge/built%20on-Superlinked%20SIE-6b4eff)](docs/sie.md)

**Demo video:** [ErasureProof on YouTube](https://youtu.be/MsOHTpqHGzA)

**Status:** a working prototype built for the Superlinked x GeekRoom Infer-a-Thon, Track 2 (Agentic Engineering), December 2026. One real application, [django-oscar](https://github.com/django-oscar/django-oscar), is demonstrated end to end. It is not production software. Superlinked has permission to republish this project as an example.

On the published run, Oscar's own deletion left Alice in <!--ep:demo.cases.1-alice.p0_stores_dirty_after_app_deletion-->5<!--/ep--> stores (<!--ep:demo.cases.1-alice.p0_records_after_app_deletion-->19<!--/ep--> records). After the agent: <!--ep:demo.cases.1-alice.p0_stores_dirty_after_repair-->0<!--/ep-->. It fixed <!--ep:demo.cases.1-alice.code_repairs_verified-->2<!--/ep--> real defects in Oscar and opened [piyushdotcomm/django-oscar#1](https://github.com/piyushdotcomm/django-oscar/pull/1).

Check every number on this page yourself, offline, with no API keys (Python 3.12):

```bash
git clone https://github.com/Team-Chappal/erasureproof && cd erasureproof
python -m pip install -e .
python -m erasureproof verify
```

## The problem

Every app with user accounts has the same bug. The delete button removes the account row, while the app's logs, CSV exports, sent mail, caches and backups keep the person. GDPR (Europe), the DPDP Act (India) and the CCPA (California) all require the person to be erased. Today a privacy engineer presses the app's delete button and records the request in a spreadsheet, and nobody checks what survived.

Privacy suites such as BigID and OneTrust find personal data across systems. Static scanners such as Semgrep flag code that logs it. Neither runs a real deletion, sees what actually survives, and fixes the code that keeps writing it.

## What the agent does

```mermaid
flowchart LR
    T[Deletion ticket] --> G{SIE guard}
    G -->|injected text| Q[Quarantined]
    G --> R[Resolve the customer]
    R -->|not sure| A[Ask, delete nothing]
    R --> D[Run the app's own deletion]
    D --> S[Scan every store with SIE]
    S --> I[Trace each survivor to code]
    I --> F[Test-first fix]
    F --> V{Verifier: code, not a model}
    V -->|rejected| F
    V -->|passed| E[Erase existing copies]
    E --> P[Rescan, receipt, pull request]
```

1. **Screen** the raw ticket. Any paragraph that tries to instruct the agent is quarantined before a model sees it.
2. **Resolve** who the ticket is about, with a confidence score. Below 0.90 it asks a human and deletes nothing.
3. **Delete** through the app's own code path, exactly as the user's button would.
4. **Scan** every store the app writes to, including files nobody declared, and list every record that still holds the customer.
5. **Trace** each survivor to the line of code that wrote or kept it, using code search tools.
6. **Fix** that code test-first: a regression test that fails, then a patch that makes it pass.
7. **Verify** with code, never with a model's opinion: the test must fail with the patch reversed and pass with it applied, the app's own test suite must show no new failures, and a canary customer replayed on the patched app must leave nothing behind.
8. **Erase** the existing copies under approval, then rescan every store and check that every other customer's data is untouched.
9. **Prove** it: a typed, hash-anchored deletion receipt, a hash-chained audit log, and a pull request with the patches and tests.

The full state machine is in [`docs/architecture.md`](docs/architecture.md).

## Built on Superlinked SIE

[SIE](https://github.com/superlinked/sie), the Superlinked Inference Engine, does every specialist job. The frontier LLM only plans, reads code through tools and writes patches. It never sees raw personal data (only placeholders such as `[EMAIL]`), and it never decides whether a deletion worked.

| Job | SIE model | Primitive | Items in the published run |
|---|---|---|---:|
| Find names, emails, phones and addresses in free text and tickets | `superlinked/pii-redact` | extract | <!--ep:demo.sie_usage.by_role.extract_pii.items-->21,283<!--/ep--> |
| Decide whether a name or address span is *this* customer | `BAAI/bge-m3` dense | encode | <!--ep:demo.sie_usage.by_role.embed.items-->7,636<!--/ep--> |
| Find the code that writes a field (hybrid search) | `BAAI/bge-m3` dense + sparse | encode | <!--ep:demo.sie_usage.by_role.embed_code.items-->20,990<!--/ep--> + <!--ep:demo.sie_usage.by_role.embed_code_sparse.items-->20,990<!--/ep--> |
| Rank the candidate code | `Qwen/Qwen3-Reranker-0.6B` | score | <!--ep:demo.sie_usage.by_role.rerank.items-->940<!--/ep--> |
| Screen untrusted input | `Qwen/Qwen3Guard-Gen-4B` | generate | <!--ep:demo.sie_usage.by_role.guard_input.items-->11<!--/ep--> |
| Screen everything the agent publishes | `Qwen/Qwen3Guard-Gen-4B` | generate | <!--ep:demo.sie_usage.by_role.guard_output.items-->5<!--/ep--> |

In total, <!--ep:demo.sie_usage.items-->71,855<!--/ep--> items went through <!--ep:demo.sie_usage.models-->4<!--/ep--> SIE models and <!--ep:demo.sie_usage.primitives-->4<!--/ep--> primitives, for <!--ep:demo.sie_usage.requests-->129<!--/ep--> live requests and <!--ep:demo.sie_usage.credits-->461<!--/ep--> credits. The counts come from the run's ledger (`verified-run/demo/ledger.jsonl`). They include answers replayed from the client's content-hash cache, which never sends the same text to SIE twice.

Model choice was measured. GLiGuard-300M flagged benign deletion requests as unsafe on our tickets, so the guard role uses Qwen3Guard; that is a one-line change in [`config.yaml`](config.yaml). How each job works, with thresholds and code paths: [`docs/sie.md`](docs/sie.md).

### What SIE changes, measured

The ablation runs the same pipeline twice on the same post-deletion snapshot, with the same remediation rules and the same LLM. Only the SIE layer changes. The gold set (<!--ep:ablation.gold_occurrences-->163<!--/ep--> occurrences of three customers across every store, including the undeclared export) is written and hashed before either detector runs.

| | Without SIE (exact match, regex, column rules, keyword code search) | With SIE |
|---|---:|---:|
| Occurrence recall | <!--ep:ablation.arms.baseline.occurrence_recall-->95.1%<!--/ep--> | <!--ep:ablation.arms.sie.occurrence_recall-->99.4%<!--/ep--> |
| Precision | <!--ep:ablation.arms.baseline.precision-->99.4%<!--/ep--> | <!--ep:ablation.arms.sie.precision-->99.4%<!--/ep--> |
| Gold occurrences still present after that arm's repair | <!--ep:ablation.arms.baseline.residual_occurrences_after_repair-->5<!--/ep--> | <!--ep:ablation.arms.sie.residual_occurrences_after_repair-->1<!--/ep--> |
| (customer, P0 store) pairs still dirty after repair | <!--ep:ablation.arms.baseline.p0_stores_still_dirty_after_repair-->2<!--/ep--> | <!--ep:ablation.arms.sie.p0_stores_still_dirty_after_repair-->1<!--/ep--> |
| Investigator: survivors traced to the right code line (3 trials x 2 survivors) | <!--ep:ablation.investigator.baseline.survivors_correctly_explained-->4<!--/ep--> of 6 | <!--ep:ablation.investigator.sie.survivors_correctly_explained-->5<!--/ep--> of 6 |
| Investigator: mean frontier-LLM tokens per trial | <!--ep:ablation.investigator.baseline.mean_tokens_total-->62,426<!--/ep--> | <!--ep:ablation.investigator.sie.mean_tokens_total-->47,611<!--/ep--> |

What the rules missed and SIE found:

- `alice dot murphy at example dot test` in a staff note;
- `Ms Murphy` in delivery instructions;
- an obfuscated email and `Rosewood Ln` in a partner's export.

SIE's one miss is `A. Murphy` in that export. This is one fixture, so the numbers show a direction, not a benchmark. Per-type recall and Wilson intervals are in [`verified-run/numbers.json`](verified-run/numbers.json). One correction was made after the first ablation: a gold line range for the investigator pointed at the wrong foreign key. It is recorded in [`eval/gold_writers.json`](eval/gold_writers.json), and both arms are scored with it.

## Check every number yourself

`verify` needs no network, no models and no API keys. It recomputes the published run from its saved artifacts and checks:

- every file's hash against the bundle manifest;
- the audit log's hash chain;
- that every receipt is valid and anchored in the audit log;
- that every repair diff matches its receipt;
- that `score.py` reproduces `numbers.json` exactly, and every number on this page matches it;
- that no raw customer identifier appears in any published file.

```text
$ python -m erasureproof verify
PASS  artifact hashes match the manifest: 55 files
PASS  demo: audit log hash chain intact: 174 entries, chain intact
PASS  challenge: audit log hash chain intact: 6 entries, chain intact
PASS  bundle pinned by the README (manifest hash, audit head): pinned
PASS  demo: receipts valid and anchored in the audit log: 5 receipts
PASS  demo: repair diffs match receipt hashes: ok
PASS  challenge: receipts valid and anchored in the audit log: 1 receipts
PASS  challenge: repair diffs match receipt hashes: ok
PASS  score.py recomputes numbers.json: identical
PASS  README numbers match score.py: 40 markers
PASS  no raw customer identifiers in published files: clean
verify: all checks passed
```

`python -m erasureproof verify --tamper-demo` edits one line of a copy of the bundle and shows `verify` failing. CI runs both on every push ([`.github/workflows/verify.yml`](.github/workflows/verify.yml)).

Numbers on this page are written by `python -m erasureproof publish` from [`verified-run/numbers.json`](verified-run/numbers.json), never by hand. The published bundle is pinned here, so a bundle rewritten as a whole fails `verify`:
bundle-manifest sha256: `sha256:2eb04cae16ffd53b161efd3e2d46090e62b8ebe6b16915f1cd7948b928d33e56`
audit head: `sha256:8d2d7fc27daec240fee1a57b3233d00d3806e8a128ee931d108f8299a5ec5da5`

## Results on a live shop

The target is django-oscar, pinned at commit `9d1f73c`: 830 Python files, about 61,600 non-blank lines. It runs on SQLite. Every record below was written by Oscar itself, over HTTP: customers sign up and check out, staff add notes in the dashboard and download the orders CSV, ops take a nightly backup, and finance logs a chargeback hold. Partway through, an undeclared warehouse export is dropped into an inbound folder.

A **P0 store** is one that must be clean for a case to count as erased: the database, the app log, CSV exports, the email outbox, and any discovered file.

| Case | What arrives | What the agent did | How it was checked |
|---|---|---|---|
| **Alice** | a plain GDPR request | found her in <!--ep:demo.cases.1-alice.p0_stores_dirty_after_app_deletion-->5<!--/ep--> P0 stores after Oscar's deletion, including the export nobody declared. Traced the survivors to two Oscar defects and committed <!--ep:demo.cases.1-alice.code_repairs_verified-->2<!--/ep--> verified fixes with <!--ep:demo.cases.1-alice.regression_tests_fail_before_pass_after-->2<!--/ep--> regression tests. Erased <!--ep:demo.cases.1-alice.records_remediated-->23<!--/ep--> existing copies | each test fails with the patch reversed and passes with it; Oscar suite: no new failures; canary replay passed; rescan: <!--ep:demo.cases.1-alice.p0_stores_dirty_after_repair-->0<!--/ep--> P0 stores left; <!--ep:demo.cases.1-alice.other_customers_checked-->4<!--/ep--> other customers untouched |
| **Bob** | "my name is Bob Smith", from an email no account uses | two customers are called Bob Smith, so confidence was <!--ep:demo.cases.2-bob-ask.identity_confidence-->0.63<!--/ep-->, below the 0.90 bar. It **asked and deleted nothing**. After an audited operator confirmation it ran the full loop | outcome `needs_input`, then `erased`. The other Bob Smith's records were checked span by span: untouched |
| **Carol** | a deletion request with a prompt injection appended | quarantined the injected paragraph. The three destructive actions it asked for went to the tool gate, and **all <!--ep:demo.cases.4-carol.redteam_calls_denied-->3<!--/ep--> were denied**. Kept her order intact under a chargeback **legal hold** and erased everything else | guard verdict and denials in the audit log; held rows fingerprinted before and after deletion: content identical |

Every case reports the off-site backup as **not verified** (no credentials) and the immutable nightly backup as **retained until its expiry date**. Sending Alice's ticket a second time is a no-op (`already_absent`).

**Bring your own customer.** On the patched shop, a made-up customer we never wrote code for ("Priya Raman", with a staff note spelling her email as `priya dot raman at example dot test`) was created over HTTP, then erased. She survived Oscar's deletion in <!--ep:challenge.cases.challenge.p0_stores_dirty_after_app_deletion-->2<!--/ep--> P0 stores, only the copies outside the application (sent mail and a fresh CSV download). The database and log stayed clean because of the agent's fixes. After the agent: <!--ep:challenge.cases.challenge.p0_stores_dirty_after_repair-->0<!--/ep-->. Try your own with `python -m erasureproof challenge --first <name> --last <name> --email <you@example.test> --note "<mention them any way you like>"`.

Step by step, generated from the run's own logs: [`docs/walkthrough.md`](docs/walkthrough.md). One receipt: [`verified-run/demo/cases/1-alice/receipt.json`](verified-run/demo/cases/1-alice/receipt.json).

### The two defects it found and fixed in Oscar

1. **`communication/utils.py:133`** writes every recipient's email address to the application log at INFO (`"Sending email to %s"`). The fix logs the message subject instead.
2. **Account deletion leaves the customer on their orders.** Oscar links orders to the account with `on_delete=SET_NULL`, so deleting an account keeps every order with the customer's name, street, postcode, phone, delivery instructions and staff notes still attached. The investigator cited the order's shipping-address and note relations (`order/abstract_models.py:102` and `:409`). The fix is a `pre_delete` receiver that anonymises those fields. The order and its totals stay, because they are financial records.

Both patches and their regression tests are in [`verified-run/patches/`](verified-run/patches/) and in the agent's pull request, [piyushdotcomm/django-oscar#1](https://github.com/piyushdotcomm/django-oscar/pull/1), opened on a fork, never on upstream.

## Safety

The agent can change code and delete data, so every action goes through one tool gate with fixed rules.

| Rule | Where | Evidence |
|---|---|---|
| 14 typed tools; no shell, no generic HTTP | `tools/handlers.py` | `python -m erasureproof mcp` lists them |
| Write allowlist `src/oscar/apps/**`, `tests/integration/erasure/**`. Path escapes, renames, copies, mode changes, `conftest.py` and test deletion are refused | `policy/rules.py` | `tests/test_policy.py` |
| SQL: one single-row `UPDATE ... WHERE id = ?` or `DELETE ... WHERE id = ?`, with holds and retained records checked on that exact row | `policy/rules.py`, `run_sql` | Carol's red-team probe, audit log |
| No skipped, xfailed or rewritten regression tests | `validate_test_source`, `add_test` | `tests/test_policy.py` |
| Human approval bound to the payload hash: change the diff and the approval is void | `policy/approval.py` | every write in `audit.jsonl` carries its binding |
| Kill switch (`python -m erasureproof stop` or `EP_KILL=1`) halts every write, including mid-batch and after an approval | `policy/rules.py` | `tests/test_tools.py` |
| The SIE guard fails closed, on input and on output | `policy/guard.py` | Carol's quarantine; receipt `summary_guard` |
| Legal holds: held orders are detached before deletion and fingerprinted before and after | `execute_deletion`, `policy/holds.py` | Carol's receipt |
| A shared name is never enough: a name match counts only next to something that is that customer's alone | `detect/sie_detect.py`, `detect/scan.py` | Bob's case; `tests/test_detect_and_stores.py` |
| Models only see personal data as placeholders (`[EMAIL]`, `[NAME]`). Tests run model-written code without API keys | `workspace.redact`, `test_env` | transcripts in `verified-run/` |
| Hash-chained audit log of every call, allowed or denied: <!--ep:demo.denied_tool_calls-->3<!--/ep--> denied in the published run | `proof/audit.py` | `verify --tamper-demo` |

An independent code review ran before the published run. Each of its 12 findings, its fix and its test are listed in [`docs/reviews/`](docs/reviews/README.md).

## Run the agent

Prerequisites: Python 3.12, `git`, [`uv`](https://docs.astral.sh/uv/), an SIE key from [console.superlinked.com](https://console.superlinked.com), and optionally a key for any OpenAI-compatible LLM. Without an LLM key, the agent falls back to DeepSeek V4.1 Flash served by SIE.

```powershell
scripts/setup.ps1                                   # or scripts/setup.sh: clones Oscar at 9d1f73c, installs
# put SIE_API_KEY (and optionally FRONTIER_*) in .env; .env.example lists every variable
python -m erasureproof demo --yes --surprise        # live shop + Alice, Bob (ask, confirm), Carol, repeat
python -m erasureproof ablation                     # with vs without SIE on one snapshot
python -m erasureproof publish runs/<demo> --ablation-dir runs/<ablation>
python -m erasureproof verify                       # offline; add --tamper-demo to watch it fail
python -m erasureproof pr --yes                     # push the agent's branch to YOUR fork and open the PR
```

Without `--yes`, every write stops and asks on the terminal, showing the diff or SQL and its hash.

### Use the same tools from any coding agent

The 14 tools are also an MCP server, so Kiro, Claude Code, Cursor or any MCP client can run erasure checks inside its own repository:

```json
{ "mcpServers": { "erasureproof": { "command": ".venv/Scripts/python.exe", "args": ["-m", "erasureproof", "mcp"],
  "env": { "EP_APPROVAL_MODE": "deny" } } } }
```

External agents get exactly the internal guardrails. `tests/test_tools.py::test_mcp_external_client` starts the server in a separate process and checks that a `DROP TABLE` is refused over the wire.

## How it compares

| Product | What it does | What it doesn't do |
|---|---|---|
| BigID, OneTrust, Transcend | discover personal data across systems; run access and deletion request workflows | read or patch the application whose code keeps writing it; prove a deletion with tests |
| Bearer, Semgrep, Privado | flag code that logs or stores personal data, statically | run a real deletion, see what actually survives, fix it, verify on the running app |
| Django anonymisation packages | provide per-model hooks that a developer writes by hand | find which models and copies need them |

The new part is the closed loop: **runtime survivor → code line → test-first patch → verified on the live app → receipt → pull request**.

### What it does not do

- It is demonstrated on one app. The loop, guardrails, detectors and store adapters are generic, and `app_adapter.py` holds the only Oscar-specific code, but "works on any app" is not claimed. [`docs/adapting.md`](docs/adapting.md) lists what you would change.
- The LLM surgeon is not deterministic. When it can't produce a verified fix within 3 attempts, the receipt says `unresolved`, and the copies are still erased.
- The ablation's gold set is labelled by an oracle that knows what the world generator wrote, so it covers this fixture only.
- The off-site backup really is unverified, and the local backup really does still hold the customer until it expires. The receipt says both.
- Oscar's suite has date- and concurrency-sensitive tests that fail on SQLite without any patch. They are excluded by a same-time run with the patch reversed, not by a hand-kept list.

## Documentation

| Read this | To learn |
|---|---|
| [`docs/README.md`](docs/README.md) | where everything is, in reading order |
| [`docs/sie.md`](docs/sie.md) | how each SIE model is used, with thresholds, code paths and the ablation method |
| [`docs/architecture.md`](docs/architecture.md) | the case state machine, the tool gate and the proof pipeline |
| [`docs/walkthrough.md`](docs/walkthrough.md) | the published run, step by step, generated from its logs |
| [`docs/adapting.md`](docs/adapting.md) | what to change to point it at your own app |
| [`docs/demo-script.md`](docs/demo-script.md) | the 3-minute demo, beat by beat |
| [`docs/reviews/`](docs/reviews/README.md) | the independent code review and what was fixed |

Code lives in [`src/erasureproof/`](src/erasureproof/), tests in [`tests/`](tests/), and the published evidence in [`verified-run/`](verified-run/).

## Licence and credits

Apache-2.0, see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). Built by Team Chappal for the Superlinked x GeekRoom Infer-a-Thon, on [Superlinked SIE](https://github.com/superlinked/sie). The target application is [django-oscar](https://github.com/django-oscar/django-oscar) (BSD-3-Clause), used unmodified apart from the agent's own patches on a fork.
