# Floorplan

**An engineering agent that won't claim a fix it can't prove.**

A floorplan is what you check the building against. Here the floorplan is the repository's test suite: the agent triages a real failing test, finds the code, patches it, and cannot finish until the failing test fails on the base commit, passes on its patch, and the neighbouring tests still pass — or it says it is not sure.

> **Status: day 1 — 2026-12-03.** The official Track 2 brief is aligned, and the target is verified rather than assumed: `tobymao/sqlglot`, **165,016 Python lines**, 260 files, **618 test functions**, whose oracle runs on this machine in **3.9 s** (28 tests, 1,052 subtests). The agent loop, MCP tool server and SIE integration are being built now. Every number below will be replaced by a measured one; the ones that do not move get published as not moving.

## Workflow

1. **Triage** a real failure: SIE `extract` pulls the error line, exception type and failing symbol out of the traceback; SIE `classify` labels the failure kind, which selects the repair strategy.
2. **Locate** the code: SIE sparse + dense `encode` retrieves candidate files from 165k lines, `rerank` orders them against the failure, and the agent reads the top candidates through MCP tools.
3. **Plan and patch** through tools — `search_code`, `read_file`, `apply_patch`, `run_tests`, `git_diff` — never by editing files directly. A frontier LLM plans; SIE `decide` picks among measured strategies.
4. **Prove**: the same test must fail on base and pass on the patch, neighbours must not regress, and the run repeats three times so a flaky pass cannot be mistaken for a fix.
5. **Receipt**: every model call, tool call, price and test result is written to an append-only JSONL receipt, and `floorplan verify` replays the proof offline.

When any link in that chain breaks, the agent **stops and reports uncertainty** instead of claiming a fix.

## Input

- A repository (a real one; this project targets a 165k-line Python repo) and one failing test case, mined from the repository's own bug-fix history: base commit, failing test id, and the upstream fix that resolves it.
- A frontier LLM for planning, and a `SIE_API_KEY` for the specialist steps.
- A configuration file declaring the **write allowlist** — the paths the agent may modify — and whether the branch is shared (which turns on the approval gate).

## Action

Floorplan runs the job end to end through its MCP server. Four things can happen to a tool call: it is **executed**, **refused by the allowlist**, **refused by the destructive-action blocker**, or **held for human approval**. Every outcome is logged. The proof gate is the product: a patch without a fail-on-base / pass-on-head / no-regression transcript is not a fix, it is a hypothesis.

## Proof

Each number is recomputed from a saved run with a control group and downloadable as JSON:

| Number | What it means | The unflattering version |
|---|---|---|
| **Verified pass rate, with SIE vs without SIE** | Same cases, same frontier model, specialist steps on vs off — the brief's required number | If SIE does not move it, we publish that |
| **Claims vs proofs** | How often a "fixed" claim survives the gate; the gap is the reason this agent exists | A high claim rate with low proof rate is the finding |
| **Tokens and time-to-diagnosis, with vs without SIE** | Whether the specialist steps actually pay for themselves | Retrieval can cost more than it saves on small failures |
| **Blocked unsafe action** | At least one plausible destructive command refused with its reason | A block that only stops nonsense proves nothing |

`runs/<id>/certificate.json` and `runs/<id>/receipts.jsonl` are committed for every published number, and `python -m floorplan verify runs/<id>` reproduces the certificate without network access.

## Safety

| Mechanism | Rule |
|---|---|
| Allowlist | writes only under configured paths; tests and fixtures are read-only |
| Approval | a patch bound for a shared branch needs an explicit human yes |
| Destructive block | `git reset --hard`, `git push --force`, `rm -rf`, test/fixture deletion are refused before they run |
| Log | append-only JSONL: tool call, model, price, test result, decision |

## SIE carries the work

The frontier model plans; SIE does the work around it. Five primitives plus `decide`, each on a named step:

`extract` (traceback fields) · `classify` (failure kind) · `encode` (retrieval, sparse + dense) · `rerank` (candidate ordering) · `decide` (`/v1/decisions`, repair strategy) · `guard` (tool-call vetting) · and the SIE MCP server for integration.

## Repository map

| Path | Contents |
|---|---|
| [`docs/ALIGNMENT.md`](docs/ALIGNMENT.md) | Requirement-by-requirement audit against the official Track 2 brief |
| [`docs/problem-statement.md`](docs/problem-statement.md) | The event brief |
| [`docs/sie/`](docs/sie/) | SIE reference documentation snapshot used while building |
| [`research/`](research/) | Prior art, landscape sweeps, white-space analysis, the council result |
| [`scripts/check_repo.py`](scripts/check_repo.py) | Repository invariants, run in CI on every push |

## Development

```bash
python scripts/check_repo.py      # repository invariants
cp .env.example .env              # add your SIE_API_KEY from https://console.superlinked.com
```

The agent, MCP server and measurement harness land in the next commits.

## Licence

Apache-2.0 — see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).

Superlinked has permission to republish this project as an example.
