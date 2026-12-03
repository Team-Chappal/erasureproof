# Track 2 alignment — audit against the official brief

The official brief (released with the problem statements) judges one thing: **an agent that does a real engineering job end to end and shows that it worked.** Its own words: *"Focus on the agent. The quality of your agent, its capabilities, reasoning, and ability to solve the given problem will matter."* SIE is required, but explicitly as a **supporting** capability — *"there's no minimum number of models or capabilities."*

That is a narrower frame than the scoring rubric we had been optimising (which gave 50 of 100 points to "the sponsor's tech is the reason the project exists"). Both matter, but **the agent is the product and SIE is the engine**, not the other way round. This document is the correction.

## Requirement by requirement

| The brief says | How Floorplan meets it | Status |
|---|---|---|
| **Pick a real engineering job** — writing or migrating code, reviewing PRs, testing, fixing CI, on-call | Be the CI repair agent: ingest a real CI failure, classify it, reproduce it, patch it, prove it — across failure classes and repositories | chosen; case miner verified (3 cases in 12.7 s) |
| **Work on something real**: 50,000+ lines, a running system, or real history | Target repo: `tobymao/sqlglot` — **165,016 Python LOC**, 260 files, **618 test functions**, MIT, 9,840★, pushed 2026-12-02 (verified by clone, not by claim) | verified |
| **Use SIE** beyond a single embeddings call | Five primitives + `decide` + guard, each on a named step (table below) | to build |
| **Do things through tools**: MCP or tool calls to search, edit, run tests, patch, open a PR | Our own MCP server: `search_code`, `read_file`, `apply_patch`, `run_tests`, `git_diff`, `open_pr` | to build |
| **Check its own work** — tests pass, build green, pod healthy; "the model said it's fixed" is not proof | The oracle is the repo's own pytest suite: the failing test must **fail on base and pass on head**, neighbours must not regress, and the run repeats ×3 to catch flakiness | to build |
| **Not break anything** — allowlist, human approval before changing a system or shared branch, block destructive actions, keep a log | Four separate mechanisms: path allowlist, approval gate on writes to shared branches, a destructive-action blocker, and a JSONL receipt log (see Safety) | to build |
| **Demo**: 3 real cases, how each was checked, a measured number, one blocked action or honest uncertainty | 3 mined cases end to end + pass rate, tokens and time-to-diagnosis **with and without SIE** + one blocked destructive call | to build |
| **README begins with Workflow / Input / Action / Proof** | Yes, and those four sections describe this agent, not the infrastructure | done |

## The job, stated concretely

> Given a repository and a real CI failure, work out what class of break it is, reproduce it, patch it through tools, and prove the repair: the failing test fails on the base commit, passes on the patch, and the surrounding tests still pass — or refuse to claim a fix.

That is a category of work, not one bug. The width comes from the failure taxonomy (behaviour/dialect, API/signature, collection/fixture, flaky/ordering) and from being repo-agnostic: the loop only needs a git repository, a test command and an oracle. The depth comes from the proof gate, which is the same for every class and cannot be satisfied by a model's opinion.

## Where SIE carries the work

Frontier LLM does planning and reasoning. SIE does the work around it — the brief's own division of labour.

| Step | SIE capability (brief vocabulary) | Why a specialist beats the frontier model here |
|---|---|---|
| Read the failure | **structured extraction** | pull error line, exception type, failing symbol, file/line out of a raw traceback — cheap, deterministic schema |
| Label the failure | **classify** | import error / assertion / fixture / timeout / API change, which decides the repair strategy |
| Find the code | **retrieval** (sparse + dense embeddings) | 165k lines do not fit in a prompt; retrieval is the only way in |
| Order candidates | **reranking** | the top-20 retrieval results still need ordering by relevance to the traceback |
| Choose a strategy | **decide** (`/v1/decisions`, `/v1/systemone`) | pick among measured repair strategies instead of free-text reasoning |
| Vetting the tool call | **guard** | block a patch or command that would delete tests, `reset --hard`, or write outside the allowlist |
| Agent integration | **SIE MCP server** | exposes the above to the agent as tools rather than bespoke HTTP calls |

Measured, not asserted: the with/without-SIE comparison runs the same cases, same frontier model, same seeds, SIE on vs off.

## Safety model (four mechanisms, not one)

| Mechanism | Rule |
|---|---|
| Allowlist | writes only under configured paths; the test suite itself is read-only |
| Approval | any patch destined for a shared branch requires an explicit human yes in the CLI |
| Destructive block | `git reset --hard`, `git push --force`, `rm -rf`, fixture deletion and test deletion are refused before execution |
| Log | every tool call, model call, price and test result goes to an append-only JSONL receipt |

The blocked action is a demo requirement, so at least one case shows a plausible-looking command being refused with the reason.

## The four days

| Date | Deliverable |
|---|---|
| **Dec 3 (today)** | Target repo pinned; case mining from real bug-fix commits (fail-on-base, pass-on-head); MCP tool server; safety layer; repo scaffolding |
| **Dec 4** | Agent loop end to end on the first 3 cases; SIE retrieval + rerank + extract + classify wired in; receipts |
| **Dec 5** | Full measurement sweep (≥10 cases, with and without SIE); `decide` + `guard`; blocked-action case; `JUDGES.md` |
| **Dec 6** | Tests, CI, Dockerfile, README numbers, demo recording, submission dry-run |
| **Dec 7** | Submit before the deadline; buffer for the unexpected |

## Risks, stated plainly

- **SIE key** — everything except the SIE calls can be built without it; the measurement numbers cannot. This is the one hard dependency.
- **Case mining quality** — some sqlglot bugs need dialect-specific knowledge a frontier model may not have. We need ≥10 clean cases; if the yield is low, the fallback is a second repository and the same miner.
- **No Docker** on this machine, so the demo runs the agent locally rather than in a cluster. The brief allows any real repo, so this costs us nothing.
- **Time** — four days for a five-primitive integration. The measurement sweep is the piece that gets cut first if something slips; the three demo cases are the piece that does not.
