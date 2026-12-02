# Council result — top 10 ideas, scored against the real rubric

Three rounds ran. This file is the final ranking, the reasoning, and the one thing I would ship.

## Round log (honest)

| Round | Agent | Lens | Delivered |
|---|---|---|---|
| 1 | `novelty-prober` | prove absence with GitHub queries | ✅ `novelty.md` — 16-concept matrix, 36 exact queries, 10 ideas |
| 1 | `winner-analyst` | reverse-engineer prior winners | ✅ `winners.md` — counted the 234, 7-rule winning shape, 10 ideas |
| 1 | `gap-hunter` | practitioner complaints, URL-cited | ✅ `gaps.md` — 6 pains, 8 ideas |
| 1 | `analog-scout` | mechanisms from other safety-critical fields | ❌ no output (ran >90 min, never wrote) |
| 2 | `judge-depth` | technical depth / SIE load-bearing | ❌ no output |
| 2 | `judge-stage` | originality / demo impact | ❌ no output |
| 3 | Lead | merged, deduped, forced rank | this file |

Three of seven agents produced; the two judges did not, so **I scored the union myself** using `research/council/SCORING.md`. Treat the numbers below as one strong opinion, not a committee vote.

## The three facts that decide everything

1. **50 of 100 points are "SIE is the reason the project exists" (25) + "integration depth" (25)**, and the rubric says the **most credit goes to a custom plugin or a contribution to the sponsor's repo**. A project that would survive deleting SIE cannot score above ~12/25 on relevance no matter how good it is.
2. **The previous event's anti-pattern list was its modal submission.** Of the 14 Bifrost-track repos counted, ~5 were stale-answer checkers, 3–4 agent arenas, 2–3 token-saving coding agents — exactly the three themes the rubric warns about. The theme that year was "fewest tokens", so everyone converged there. **Our event's theme is different ("does a real job… shows you it got it right"), so the modal submission will be a coding agent that claims success.** Do not be the mode.
3. **Everything built for that hackathon sits at 0–3★; the sponsor's repo has 10,163★.** The prize is granted by a judge reading a repo. Optimise for the read: front-page numbers, tests visible, `JUDGES.md`, receipts — not for stars.

## The winning shape, extracted from the repos that actually won

> A loop that cannot terminate until a **machine outside the model** says "pass", front-paged by **2–4 numbers from a saved run with a control group**, where the **sponsor's model heterogeneity is the only reason the loop survives**, and one of the published numbers is **unflattering**.

Seven rules with evidence are in `winners.md` §4. The operative consequence for us: pick a job with an **external oracle** (test, compiler, simulator). A domain where "good" is judged by another model is the worst place to compete, because the judge cannot see a pass/fail.

## The white space (this is the thesis)

Every empty cell the prober found is about **verifying inference decisions, not observing them**:

| Empty cell | Search evidence |
|---|---|
| Per-step model contracts | `per-step model contract` (≥3★) → **1** result, an output-schema validator |
| Routing-decision audit / receipts | `routing decision audit` → 16 total, **0 relevant** |
| Semantic-cache **abstention** | two queries → **0** (base is crowded: GPTCache 8,235★) |
| Inference SLO / quality floor | `inference SLO quality` → **0** |
| Action-level cost forecasting | `cost forecasting tool call` → **1** |

**Six cells, one field: the inference layer cannot justify or guarantee its own choices.** That is broad ("a bit broad", as the feedback demanded), it is SIE-native because it only makes sense when models have different prices and capabilities, and it is not a tiny gap with a layer on top.

Kills that came out of the evidence (do not re-litigate these):
- **Model-swap regression over traces** — owned twice: OrcaReplay 1,269★, Tracely-ai 1,118★.
- **Per-step cost attribution** — agentacct 752★.
- **Guard catch rate** — gstack publishes 98.1% of 948 destructive commands from 254,322 replayed; the number is taken.
- **Token-saving anything** — named anti-pattern, and the previous event's most contested cluster.
- **Stale-answer checker / agent arena / benchmark leaderboard** — the modal submission.

---

# The final top 10

Core score = relevance /25 + originality /15 + depth /25 = /65. The other 35 (code substance 10, engineering 10, docs 5, activity 5, fit 5) are execution and are achievable for any of these — budget ~31–33.

| # | Idea | Rel | Orig | Depth | **Core** | One line |
|---|---|---|---|---|---|---|
| **1** | **Floorplan** — compile a certified per-step model policy | 25 | 14 | 24 | **63** | Give it your agent's steps and a quality floor; it measures every SIE specialist's price/accuracy, compiles the cheapest policy that clears the floor, enforces it, and emits a receipt per run — or refuses to run. |
| 2 | **Specialist Auction** | 23 | 14 | 24 | **61** | Each agent step posts a job; the cheapest specialist that can *certify* the previous step's output wins the bid. |
| 3 | **ReadyRoute** | 25 | 12 | 23 | **60** | Treat model readiness as a schedulable resource: predict which SIE model is warm and route each step to one that answers inside its deadline. |
| 4 | **Shadow Cabinet** | 24 | 13 | 22 | **59** | Re-run yesterday's real agent decisions against today's cheaper models; publish the rate at which the decision would have changed. |
| 5 | **Agreement Ledger** | 22 | 14 | 23 | **59** | Measure which specialist is actually right per slice by cross-examining cheap models against each other; route on measured reliability, not reputation. |
| 6 | **A Cache That Abstains** | 21 | 13 | 23 | **57** | A semantic cache whose hit is gated by a cheap correctness verifier, with a **published false-hit rate** — the one axis GPTCache and Bifrost leave open. |
| 7 | **Inference SRE** | 23 | 13 | 21 | **57** | An agent that owns its own catalogue: probes for degraded models, reroutes itself, and files the incident report as a real PR to the SIE cookbook. |
| 8 | **Preflight / Accuracy Knapsack** | 23 | 12 | 20 | **55** | Forecast the inference bill of an action before running it; allocate a fixed $/item ceiling across steps to maximise SLA. |
| 9 | **Exactly-Once** | 22 | 13 | 18 | **53** | A semantic idempotency ledger at the model-call boundary, killing the documented 2–3× replay tax (langgraph#7417, 89 comments). |
| 10 | **DriftWatch** | 20 | 13 | 19 | **52** | Contract tests for a model catalogue: detect behavioural drift in a deployed model before it breaks the agents that depend on it. |

Ties were broken by relevance (the rubric's own tie-break), then originality. Five of the ten are platform-level, which was the explicit feedback from the lost event.

**Absorbed by #1 (do not build separately):** Step Contract, Policy Compiler, Receipts, Cold-Start Governor — they are the contract layer, the compiler, the receipt format and the reliability proof of one product. Shipping them as four things is how a five-day project dies.

---

# #1 — Floorplan

**The pitch (one sentence):** *Your agent's cheap models are either good enough, with a receipt proving it, or the run refuses to start.*

**The loop (cannot terminate on a model's opinion):**
1. You declare the workflow's steps and a **quality floor** ("≥97% field exact-match"), plus a labelled eval set from real traffic.
2. Floorplan measures, **per step**, every candidate SIE specialist's accuracy and price → a price/capability map.
3. It **compiles a policy**: cheapest specialist per step subject to the floor, with an escalation path; steps that no specialist can cover are reported as **coverage gaps**, not silently routed.
4. It enforces the policy at runtime — a violating call is refused **before dispatch** — and every run emits a **receipt**: step, model, price, confidence, oracle result.
5. `floorplan verify` re-derives the whole certificate from saved artifacts, so every number on the README is reproducible offline.

**The job it does (this is what makes it Track 2, not Track 1):** run it on **certified repair** — a real repo's reverted bug fixes, where the oracle is a test that must fail on base and pass on head ×3. The repair agent's steps (localise, classify failure, extract reproduction, patch, verify) get *different* SIE models, and the certificate proves the cheap policy did not lower the fix rate. That gives the brief its "real history", its "checks its own work", and its external oracle in one move.

**Front page, 3 numbers from a saved run with a control group:**
- cost per **verified** fix vs best-single-model baseline (target: materially cheaper at equal pass rate)
- floor violations in N runs (target 0 by construction — and the one honest number is the **coverage-gap rate**, i.e. how often no cheap specialist was good enough)
- false-escalation rate

**What we contribute back (the 25-point criterion):** `sie-floorplan` Python package (policy compiler + receipt schema + verifier), **two cookbook recipes**, and a **`sie-mcp` tool** so any agent can call `compile_policy` / `verify_receipt`. That is the exact list the rubric says earns maximum credit.

**Why it wins the rubric:**

| Criterion | Why |
|---|---|
| Relevance 25 | Routing + cost + quality governance are the gateway-native list verbatim; delete SIE and the artifact (a price/capability map) cannot even be expressed |
| Originality 14 | Three empty cells at once: per-step contracts (1 hit), routing-decision audit (0 relevant), inference SLO (0). Framed as a **compiler + certificate**, not "a router" — that word is taken and penalised |
| Depth 25 | encode · score · extract · classify · rerank · generate all doing distinct work + package + recipes + MCP tool |
| Fit 5 | a real job, a real oracle, a measured number, a refusal path |
| Code / eng / docs / activity 30–33 | package + tests + CI + Dockerfile + `JUDGES.md` + commits over 5 days |

**Known risks, stated plainly:** "router" fatigue (mitigate by the compiler/certificate framing and by never saying "token saving"); the measurement pass needs `SIE_API_KEY` by day 2; and if the savings turn out to be small, publish them anyway — every winner in `winners.md` published an unflattering number.

---

# Why the runner-ups are runner-ups

- **Specialist Auction** is the most *memorable* idea and nearly as strong. It loses #1 because its certification step is another model's judgement, not an external oracle — the one thing the winning shape says to avoid.
- **ReadyRoute** has the highest relevance on paper (25) but loses depth and reality: SIE already exposes `waitForCapacity`, SDK retries and SIE Relay, so a naive readiness router is partly redundant; it only works as *deadline-aware planning across a multi-step agent*, which is a smaller product.
- **Shadow Cabinet** is excellent analysis but collides with OrcaReplay/Tracely-ai on the mechanism.
- **Agreement Ledger** needs gold labels we do not have by Dec 7.
- **Exactly-Once** is the most *useful* idea on the list and the weakest *SIE* idea: idempotency at a call boundary does not need a specialist catalogue, so relevance caps — it is a strong library contribution, not a winning submission on its own.
- **Inference SRE** demos thin ("agent files PRs" is a sentence, not a visual).

## What I need from you to start

1. **`SIE_API_KEY`** — day 2 onward is unbuildable without it (Inference scope, console.superlinked.com). Everything before that is local.
2. **A repo to repair** — I propose mining one with ≥50k lines and a healthy suite; I will pick and justify it, but say now if you already have one in mind.
3. **Confirm the scope cut**: Floorplan ships as the product, certified repair as its demo. If you would rather ship the repair agent as the product (safer, more obviously "Track 2"), say so and I will swap the framing — the code is 80% shared.
