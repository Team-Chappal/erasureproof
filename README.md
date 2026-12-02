# Floorplan

**Your agent's cheap models are either good enough — with a receipt proving it — or the run refuses to start.**

Floorplan compiles a **certified per-step model policy** for an AI agent. It measures what every candidate SIE specialist costs and how accurate it is *on your own traffic*, then emits the cheapest policy that still clears your quality floor — and refuses to dispatch a call that would break it.

> **Status: day 0 — 2026-12-02.** The problem is selected and the white-space research is complete (see [`research/`](research/)). The build starts 2026-12-03. Nothing in this README is implemented yet: it is the contract for what gets built, and every projected number below will be replaced by a measured one. If we fail to move a number, we publish that too.

## Workflow

1. **Declare** the agent's steps, a quality floor per step, and a labelled eval set drawn from real traffic.
2. **Measure** every candidate SIE specialist, per step: accuracy on the eval set, and price per successful call.
3. **Compile** the cheapest policy that clears the floor, including an escalation path; steps no specialist can cover are reported as *coverage gaps*, never silently routed.
4. **Enforce** the policy at runtime — an out-of-policy call is refused *before dispatch*, not after the bill arrives.
5. **Receipt**: every run writes step, model, price, confidence and oracle result to an immutable receipt, and `floorplan verify` re-derives the whole certificate offline from those artifacts.

## Input

- A workflow definition: the agent's steps, the SIE primitive each step needs, and the candidate models per step.
- A quality floor per step (for example, `field_exact_match >= 0.97`).
- A labelled eval set — inputs with expected outputs — and a price ceiling.
- For code jobs: a repository and a test suite, which supply the external oracle.

## Action

Floorplan runs the measurement pass, compiles the policy, and serves that policy as the single choke point for the agent's model calls. Three things can happen to a call: it is **served** by the compiled model, **escalated** along the declared path, or **refused** because no path clears the floor. Each outcome is recorded; the refusal path is the product, not an error message.

## Proof

Three numbers, each recomputed from a saved run with a control group and downloadable as JSON:

| Number | What it means | Failure we will publish |
|---|---|---|
| **Cost per verified fix** vs best-single-model baseline | The core claim: cheaper at equal task success | If savings are immaterial, we say so |
| **Floor violations in N runs** | 0 by construction — the guard refuses before dispatch | A single violation means the guard is not the choke point |
| **Coverage-gap rate** | How often no cheap specialist was good enough, so the honest limit of the approach | This is the number we expect to be unflattering |

`runs/<id>/certificate.json` and `runs/<id>/receipts.jsonl` are committed for every published number, and `python -m floorplan verify runs/<id>` reproduces the certificate without network access.

## Why this exists

The inference layer can observe itself — dashboards, traces, cost tables — but it cannot **justify or guarantee** its own choices. That gap is measurable in public prior art: six concepts, six empty or near-empty shelves, with the exact queries recorded in [`research/council/novelty.md`](research/council/novelty.md).

Those empty cells share one shape: *per-step model contracts, routing receipts, cache abstention, quality floors, action-level cost forecasting, inference SLIs*. Every one is about **verifying a decision at the moment it is made**, not about watching it afterwards. Floorplan is that verification layer for a catalogue whose members differ in both price and capability — which is exactly when verification becomes both possible and necessary.

The full ranking of ten candidate directions, with the prior art that forced each choice, is in [`research/COUNCIL-FINAL.md`](research/COUNCIL-FINAL.md).

## SIE is load-bearing

Floorplan's artifact *is* a price/capability map over SIE's catalogue. Delete SIE and the artifact cannot be expressed: a single-model stack has no per-step choice to certify, and no per-step price to trade against accuracy.

| SIE primitive | Role in Floorplan |
|---|---|
| `encode` | semantic similarity for the eval set's near-duplicate strata |
| `score` | cheap pairwise correctness verification of a step's output |
| `extract` | structured fields that the quality floor is computed over |
| `classify` | routing the step's input to the right measurement stratum |
| `rerank` | ordering candidate answers when a step produces several |
| `generate` | the frontier path that escalation reaches for |

## What we give back

The rubric for this event gives maximum integration credit for contributing to the sponsor's ecosystem, so the deliverable is not only an app:

- `sie-floorplan` — the Python package (policy compiler, receipt schema, offline verifier).
- Two cookbook recipes for the SIE docs: *compile a policy from measured traffic* and *verify a certificate offline*.
- A `sie-mcp` tool exposing `compile_policy` and `verify_receipt`, so any MCP-speaking agent can adopt the gate.

## Repository map

| Path | Contents |
|---|---|
| [`docs/problem-statement.md`](docs/problem-statement.md) | The event brief, verbatim |
| [`docs/scoring-criteria.csv`](docs/scoring-criteria.csv) | The judging rubric this project is built against |
| [`docs/hackathon-context.md`](docs/hackathon-context.md) | Rules, deadlines, constraints |
| [`docs/sie/`](docs/sie/) | SIE reference documentation snapshot used while building |
| [`research/`](research/) | Prior art, landscape sweeps, white-space analysis, the council result |
| [`scripts/check_repo.py`](scripts/check_repo.py) | Repository invariants, run in CI on every push |
| [`tools/gh.js`](tools/gh.js) | The GitHub/website fetcher used for the research above |

## Development

There is no product code yet — the first commit is deliberately the research that justifies the shape. To check the repository invariants:

```bash
python scripts/check_repo.py
```

To prepare for the build:

```bash
cp .env.example .env      # then add your SIE_API_KEY from https://console.superlinked.com
uv sync                   # coming with the first package commit
```

## Licence

Apache-2.0 — see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).

Superlinked has permission to republish this project as an example.
