# Novelty prober — the absence map

**Lens: what does not exist.** Every count and star value below came from `node tools/gh.js search-repos` against the GitHub REST API on **2026-12-02**, with `$env:GH_TOKEN` set from `gh auth token`. Queries are reproduced verbatim so any claim here can be re-run. Counts are `total_count` for that exact query string plus the `stars:>=N` filter shown. Nothing is recalled from memory.

## Method, and the one bias that matters

GitHub repo search ANDs bare terms across **name + description + topics only**. So:

- A count of `0` proves *the phrase is absent from repo metadata*, not that the mechanism is absent. I found two mechanisms that my own queries missed under a different vocabulary — this is the single most important lesson in this file:
  - **Model-swap regression over traces** looked empty under `trace replay new model` (total=1) and `differential replay agent` (total=1, a 4★ synthetic-event tool) — but `record replay LLM` (total=38) surfaced **[Continuum-AI-Corp/OrcaReplay](https://github.com/Continuum-AI-Corp/OrcaReplay) 1,269★**, whose README says *"Fork it from any step onto a different model and see who gets it right"* and `orca compare last --from 4 --models a,b` → *"one table, one variable — the model."* And `agent trace regression test` (total=11) surfaced **[Jwuthri/Tracely-ai](https://github.com/Jwuthri/Tracely-ai) 1,118★** — *"production failures become regression tests that block the PR"* (mirror `jwuthri-cloud/Tracely-ai` 847★).
  - **Per-step cost attribution** looked thin under `per-step cost tracking agent` (total=0) but is *occupied*: `LLM cost observability` at `stars:>=500` returned 3 repos including **[mikehasa/agentacct](https://github.com/mikehasa/agentacct) 752★** — *"Breaks each task down into work steps — tools used, file…"*.
- Therefore every EMPTY below is a **candidate absence**, and I name the nearest mechanism incumbent I actually found, not just the nearest string match.
- Secondary bias: high-star spam. `LLM cascade router` returned 117★ and 113★ finance/payment listicles above real routers; `model consensus confidence` returned a 12★ whitepaper above the code. Stars alone were never used to classify.
- Rate limit: 30 searches/min; I paced at 3 s with `Start-Sleep`. 36 queries, 8 batched `pwsh` calls.

---

## The novelty matrix — 16 gateway/inference-native concepts

Legend: **CROWDED** = a ≥500★ incumbent exists and does the core thing · **THIN** = the mechanism exists but only in ≤~150★ repos, papers, or one axis of it · **EMPTY** = no repo does it, and no incumbent I found does it under other wording (stated).

| # | Concept | Queries actually run (`…` = appended `stars:>=N`) | total_count | Top real repos (★ from API) | Class | One-line justification |
|---|---|---|---|---|---|---|
| 1 | **Per-task inference budget enforcement** | `inference budget enforcement` (≥3); `token budget circuit breaker` (≥3); `agent budget guardrail` (≥3); `agent budget` (≥300) | 1 / 2 / 18 / 17 | [Grevix/aura](https://github.com/Grevix/aura) 4★; [LoveFishoO/TokenGuard](https://github.com/LoveFishoO/TokenGuard) 4★; [dshakes/compass](https://github.com/dshakes/compass) 23★; [arieradle/shekel](https://github.com/arieradle/shekel) 20★; contrast [maximhq/bifrost](https://github.com/maximhq/bifrost) 10,164★, [TokenRhythm/opensquilla](https://github.com/TokenRhythm/opensquilla) 7,175★ | **THIN** (mechanism) / toxic theme | No budget-enforcement *layer* above ~104★: per-run enforcement is tiny repos, while the 10k★ gateways enforce **org/key** budgets, not per-task. But "budget/token-saving" is an explicitly punished theme (brief line 44) — relevance is high, originality is a trap. |
| 2 | **Per-step agent cost attribution** | `agent cost attribution` (≥3); `per-step cost tracking agent` (≥3); `LLM cost observability` (≥500) | 11 / 0 / 3 | [roboticforce/sugar](https://github.com/roboticforce/sugar) 105★; [shinyfuer/frugent](https://github.com/shinyfuer/frugent) 31★; [vjvkrm/langcost](https://github.com/vjvkrm/langcost) 22★; **[mikehasa/agentacct](https://github.com/mikehasa/agentacct) 752★**; [openlit](https://github.com/openlit/openlit) 3,127★ | **CROWDED** | `agentacct` already decomposes a task into work steps with per-step cost. Phrase-absence at `per-step` hid it — do not pitch this. |
| 3 | **Model-swap regression detection over traces** | `model regression detection traces` (≥3); `trace replay new model` (≥3); `record replay LLM` (≥3); `agent trace regression test` (≥2) | 0 / 1 / 38 / 11 | **OrcaReplay 1,269★**; **Tracely-ai 1,118★**; [theagentplane/chronicle](https://github.com/theagentplane/chronicle) 26★; [silent-night-no-trace/traceforge](https://github.com/silent-night-no-trace/traceforge) 7★ | **CROWDED** | Two >1,100★ projects own replay+diff-against-another-model. Highest-collision idea in the space; kill it. |
| 4 | **Semantic cache with abstention** | `semantic cache abstention` (≥3); `semantic cache confidence threshold` (≥3); `semantic cache` (≥300) | **0 / 0** / 9 | — (none for abstention); base: [GPTCache](https://github.com/zilliztech/GPTCache) 8,235★; [codefuse-ai/ModelCache](https://github.com/codefuse-ai/ModelCache) 934★; [bifrost](https://github.com/maximhq/bifrost) 10,164★ | **EMPTY** (cell) on CROWDED base | Both abstention queries return **zero repos**. Every cache ships a cosine threshold, nobody gates a hit on a *correctness decision* nor publishes a false-hit rate. Empty cell, crowded neighbourhood. |
| 5 | **Specialist-model consensus as a confidence signal** | `model consensus confidence` (≥3); `multi-model agreement confidence` (≥3); `specialist model ensemble routing` (≥3); `abstention LLM` (≥3) | 8 / **0** / **0** / 21 | [jersobh/consensus](https://github.com/jersobh/consensus) 7★; [HaruHunab1320/parallax](https://github.com/HaruHunab1320/parallax) 6★; [craigkitterman/cross-model-code-review-skill](https://github.com/craigkitterman/cross-model-code-review-skill) 4★; prior art paper [stevenkolawole/Agreement-Based-Cascading](https://github.com/stevenkolawole/Agreement-Based-Cascading) 4★ (TMLR 2025); [facebookresearch/AbstentionBench](https://github.com/facebookresearch/AbstentionBench) 101★ | **THIN** | The only real work is a 2025 paper repo at 4★ plus toy frameworks; nothing productionises runtime agreement *as a calibrated escalation signal*. Two phrasings return exactly 0. |
| 6 | **Cascade routing with a quality floor** | `cascade routing quality floor` (≥3); `LLM cascade router` (≥3); `FrugalGPT` (≥3); `RouteLLM` (≥5); `inference SLO quality` (≥2) | **0** / 11 / 3 / 5 / **0** | [lm-sys/RouteLLM](https://github.com/lm-sys/RouteLLM) 5,748★; [stanford-futuredata/FrugalGPT](https://github.com/stanford-futuredata/FrugalGPT) 296★; [ymoslem/CRE-Router](https://github.com/ymoslem/CRE-Router) 4★; [ymoslem/awesome-llm-routing-cascading](https://github.com/ymoslem/awesome-llm-routing-cascading) 6★ | **THIN** | Cascades are a 5.7k★ research stack, but the *floor* is absent: RouteLLM/FrugalGPT optimise the average cost-quality curve; both floor phrasings return 0. A per-request or per-task **violation rate** is unoccupied. |
| 7 | **Inference circuit breaker / cold-start governor** | `inference circuit breaker` (≥3) | 4 | [sh4shv4t/inference-forge](https://github.com/sh4shv4t/inference-forge) 26★; [AshishGautamX/K8s-LLM-Scheduler](https://github.com/AshishGautamX/K8s-LLM-Scheduler) 5★; [Parv3/SynapseGateway](https://github.com/Parv3/SynapseGateway) 4★; [lamhotsiagian/model-routing-labs](https://github.com/lamhotsiagian/model-routing-labs) 4★ | **THIN** | Four hits, all generic batch/gateway breakers. **No repo describes 503 `MODEL_LOADING` prediction, pre-warm, or degradation to a warm same-capability model** — yet the track brief names serverless cold start as a first-class SIE phenomenon. |
| 8 | **Per-step model contracts** | `per-step model contract` (≥3) | **1** | [justi/ruby_llm-contract](https://github.com/justi/ruby_llm-contract) 36★ | **EMPTY** | The only hit validates an *output JSON schema* and retries on a stronger model — per-call, post-hoc. Nothing declares what a *step* may spend, which capability tiers it accepts, or what must never be called. |
| 9 | **Tool-call / action cost forecasting before execution** | `cost forecasting tool call` (≥3) | **1** | [aatakansalar/PreflightLLMCost](https://github.com/aatakansalar/PreflightLLMCost) 10★ | **EMPTY** | One 10★ repo estimates tokens for *one* API call. Nobody forecasts the **fan-out** an action triggers (tool result size → next call → next tool), i.e. the cost of the loop. |
| 10 | **Differential replay for agent comparison** | `differential replay agent` (≥3) | 1 | [potatohoney-p/weasley-trace-replay](https://github.com/potatohoney-p/weasley-trace-replay) 4★ (synthetic events) | **EMPTY** as a phrase, **occupied** in substance | See bias note: OrcaReplay's `--models a,b` compare is this mechanism. Classify by mechanism, not by string: occupied. |
| 11 | **Cheap-vs-frontier arbitration with proof of parity** | `model routing parity` (≥3); `RouteLLM` (≥5) | **1** / 5 | [gildeshiro/piebald-dynamic-subagents](https://github.com/gildeshiro/piebald-dynamic-subagents) 5★; RouteLLM 5,748★ | **THIN** | Routers predict quality; none *proves* the cheap answer is equivalent **for this request** and attaches that proof. One 5★ hit for the whole phrase. |
| 12 | **Guard calibration** | `guard calibration` (≥3) | 8 | [lawrence3699/jev-style](https://github.com/lawrence3699/jev-style) 141★; [Waffle-Liu/calibration_guard_model](https://github.com/Waffle-Liu/calibration_guard_model) 8★ (ICLR'25); [deepansh-saxena/jev-guardrails](https://github.com/deepansh-saxena/jev-guardrails) 3★ | **THIN** but **collision risk** | Real academic prior art on guard calibration; and catching-destructive-commands is the exact published headline of [garrytan/gstack](https://github.com/garrytan/gstack) (143,249★, 98.1% of 948 destructive commands). Never a headliner. |
| 13 | **Capability routing / model-capability registry** | `capability routing LLM` (≥3); `model routing parity` (≥3) | 22 / 1 | [routecraftjs/routecraft](https://github.com/routecraftjs/routecraft) 38★; [fstandhartinger/auto-model-router](https://github.com/fstandhartinger/auto-model-router) 18★; [ankit373/hydra](https://github.com/ankit373/hydra) 12★; [BlockRunAI/router-core](https://github.com/BlockRunAI/router-core) 11★ | **THIN** | A dozen sub-40★ routers all do "filter on capability, then route". Capability routing as plumbing is taken; capability *contracts with enforcement* (row 8) are not. |
| 14 | **Routing-decision audit / receipts** | `routing decision audit` (≥2); `model selection explainability` (≥2) | 16 / 20 | **zero relevant** — 284★, 24★, 22★, 8★, 7★, 6★ are noise (permissions, PMO, Arabic manifesto, Copilot BYOK gateway) | **EMPTY** | 36 hits and not one is about auditing *why this model was chosen*. Observability tools log cost/tokens; none logs the routing rationale as a checkable artifact. |
| 15 | **Inference SLO / quality-floor guarantees** | `inference SLO quality` (≥2) | **0** | — | **EMPTY** | Zero repos. "SLO" and "quality floor" do not co-occur with inference anywhere in metadata. |
| 16 | **Inference observability (as a category)** | `inference observability agent` (≥3) | 14 | [graphsignal/graphsignal](https://github.com/graphsignal/graphsignal) 278★; [Ali-hey-0/ai-runtime-lab](https://github.com/Ali-hey-0/ai-runtime-lab) 184★; [shinzo-labs/shinzo](https://github.com/shinzo-labs/shinzo) 34★; [alibaba/AILens](https://github.com/alibaba/AILens) 11★ | **CROWDED** | Observability is a product category already; any "dashboard for inference" is a re-run. |

### Read this matrix twice

- **The whole cost/budget quadrant (rows 1–2, 9) is the wrong place to stand.** It is either occupied (agentacct 752★, opensquilla 7,175★) or reads as the explicitly-punished "token-saving coding agent". Even a genuinely empty cell (row 9) inherits the smell. Use cost as a *constraint inside* a quality idea, never as the idea.
- **The empty cells cluster on verification of inference decisions, not observation of them**: contracts (8), receipts (14), floors (15), abstention (4), consensus (5), parity (11). Six cells, one theme: *"the inference layer cannot currently justify or guarantee its own choices."* That is a field, not a gap.
- **Three things I would delete from any shortlist**: model-swap regression (OrcaReplay/Tracely), per-step cost attribution (agentacct), guard catch-rate (gstack).

---

# Ten ideas that live in the THIN/EMPTY cells

Ranked by my self-score on the three criteria I can judge (relevance /25, originality /15, depth /25). Format is the brief's 9 fields. ★ = broad platform-level (6 of 10).

## 1. ★ Step Contract — typed contracts for every model call an agent makes — **63/65**

1. **Name + pitch.** *Step Contract*: every agent step declares, in code, the envelope of inference it may use — capability tiers, cost ceiling, latency ceiling, output schema, forbidden models — and the inference layer refuses calls that violate it before they are made.
2. **The job.** Whoever ships an agent pipeline. Today model choice is a string literal at 40 call sites (`model="gpt-4o-mini"`), chosen by vibes, reviewed by nobody. Platform teams cannot answer "which models is step 3 allowed to use, at what ceiling, and what must never happen" without grepping. It hurts at roll-out: one team's cheap-model experiment silently becomes the production path.
3. **SIE primitives.** `classify` + `extract` compile the contract from intent text ("must be robust to Hindi, must not exceed 300 ms, may not use OCR"); `score` checks a candidate model against the declared capability requirement; `generate` writes the fallback ladder; `guard` blocks the call at the tool boundary; `GET /v1/models` is the ground truth the contract is checked against. **Impossible without a catalogue**: a contract that names one model is a config file. A contract that names *tiers of interchangeable specialists* only exists because SIE lets you enumerate capabilities and prices per call.
4. **Never-been-done.** Nearest prior art: [justi/ruby_llm-contract](https://github.com/justi/ruby_llm-contract) 36★ — output-schema validation with fallback to a stronger model, *per call, post-hoc, no cost/latency/capability envelope*. Platform-level neighbour: [bifrost](https://github.com/maximhq/bifrost) 10,164★ enforces org/key budgets, not step envelopes. Delta: the contract is **per step of a workflow**, enforced **before** the call, with capability+latency+spend in one object. My query `per-step model contract` (≥3★) returns **total=1**, and that one is unrelated.
5. **Measured proof.** Take 3 real agent pipelines (LangGraph/CrewAI/OpenAI-Agents-SDK shapes) instrumented at the model boundary. Report: **untyped model calls per 100 steps** (target 0), **contract violations caught before dispatch** (n), **cost variance across runs** (σ per task, before/after), and one honest failure: a step whose declared ceiling made it unservable — the contract engine said so instead of failing mid-run. All computed by `score.py` over the run logs, no judge model.
6. **Contribution to SIE ecosystem.** A `sie-contract` package + an MCP tool `contract.check(step, model_call)` the agent calls through; a cookbook recipe *"contracts for agent steps"*; a `contract-lint` CI action. Directly answers "custom plugin / MCP tool / recipe" for criterion 3.
7. **Breadth.** Every agent framework has this hole; contracts are the universal shape of productionisation (OpenAPI, protobuf, SLOs). Says "platform", not "patch".
8. **Rubric self-score.** Relevance 24/25 — lives at model choice + cost + latency + governance simultaneously, and SIE is the only reason the tier set exists. Originality 14/15 — the abstraction is genuinely absent (1-hit query, no incumbent), though "policy engine" phrasing risks reading familiar; the per-step scope and pre-dispatch enforcement are new. Depth 25/25 — five primitives, MCP tool, recipe, plugin.
9. **5-day feasibility.** Risk: it can look like config if the demo is a YAML file — mitigate by making the contract *compiled from intent* by SIE and enforced at the wire. No Docker. Needs the API key for the compiler; the enforcer is pure local code, so days 1–2 can start keyless. Cheapest of the six broad ideas to make convincing.

## 2. ★ Cold-Start Governor — admission control for `503 MODEL_LOADING` — **60/65**

1. **Name + pitch.** *Cold-Start Governor*: predicts which SIE model is cold, pre-warms it with a cheap probe, and degrades an agent step to a **warm, same-capability specialist** instead of retrying into a thundering herd.
2. **The job.** Anyone running an agent on SIE serverless. Today a step hits `503 MODEL_LOADING` + `Retry-After`, the SDK backs off, every other worker retries the same cold model, and the step times out; the agent then reports a *task* failure that was really an infrastructure event. It hurts because the failure is misattributed — teams debug prompts for a cold start.
3. **SIE primitives.** `GET /v1/models` (deployed truth) + a 1-token `classify` probe as a warmness sensor; `score` to select the warm alternative within the contract's tier; `extract` to read `Retry-After`; `guard` to cap retry storm width. **Impossible without a catalogue**: with one model there is nothing to degrade to; the whole idea is that SIE has *several* models with overlapping capability and different warmness.
4. **Never-been-done.** `inference circuit breaker` (≥3★) returns **4** repos, all generic batch/gateway breakers ([inference-forge](https://github.com/sh4shv4t/inference-forge) 26★, [SynapseGateway](https://github.com/Parv3/SynapseGateway) 4★). No repo describes cold-start prediction, pre-warm, or capability-preserving degradation. [bifrost](https://github.com/maximhq/bifrost) 10,164★ has fallbacks — triggered by error, not predicted, and blind to whether the substitute is equivalent.
5. **Measured proof.** 300 scripted step calls against SIE: **p95 step latency**, **503 retries per 100 calls**, **misattributed failures** (step failures with zero *model-quality* cause, adjudicated by re-running warm), with governor on/off. Honest uncertainty is built in: if cold starts are too rare to measure, we report the injection harness's synthetic 503 rate *and say so* — that is the demo's "one honest uncertainty".
6. **Contribution to SIE ecosystem.** A cookbook recipe *"serverless resilience for agents"*, plus an upstream PR/issue if `sie-sdk` lacks a typed 503 signal, plus an MCP tool `model.warmness`.
7. **Breadth.** Every SIE user on serverless hits this on day one; the brief lists it as a first-class phenomenon. Reliability is a named gateway concern for criterion 1.
8. **Rubric self-score.** Relevance 25/25 — cold start and 429 are literally in the track statement; SIE is load-bearing. Originality 12/15 — retry/fallback is familiar machinery, the novelty is *prediction + capability-preserving substitution*. Depth 23/25 — needs multi-model probing, guard, MCP.
9. **5-day feasibility.** Biggest risk: **cold starts are not reproducible on demand** — must not bet the demo on them; build a local fake SIE that injects 503/429 and show the governor works, then confirm on real SIE once the key lands. No Docker. Real proof needs the key; the harness and the policy do not.

## 3. ★ Preflight — forecast the inference bill of an action before running it — **59/65**

1. **Name + pitch.** *Preflight*: before an agent runs a tool call, forecast the **whole downstream inference fan-out** it will trigger (result tokens → next prompt → next tool), and pick actions by predicted value per predicted dollar.
2. **The job.** Agent authors picking a tool strategy. An action's cost is dominated not by itself but by the inference it triggers: `grep` returning 4k lines costs nothing to run and $0.40 to reason about. Today the loop discovers this after the budget is gone, and the agent's only lever is a blunt step cap.
3. **SIE primitives.** `encode` + `score` match the action to a historical cost-distribution cluster; `extract` reads the tool schema and argument sizes; `classify` tags action type (read / write / network / test); `rerank` orders candidate actions by predicted value-per-cost; `guard` vetoes an action whose forecast breaks the ceiling. **Impossible without a catalogue**: the forecast must be priced against *several* candidate models at different prices — the same action is cheap or expensive depending on which tier will serve the next step.
4. **Never-been-done.** Nearest: [aatakansalar/PreflightLLMCost](https://github.com/aatakansalar/PreflightLLMCost) 10★ estimates tokens for **one** API call before execution; [mikehasa/agentacct](https://github.com/mikehasa/agentacct) 752★ attributes cost **after** the fact; [LoveFishoO/TokenGuard](https://github.com/LoveFishoO/TokenGuard) 4★ pre-calculates tokens, dedups, trips a breaker. Delta: forecasting the **loop's fan-out** and feeding it into *action selection*, scored on task success, not on tokens saved. `cost forecasting tool call` (≥3★) = **1** repo.
5. **Measured proof.** MAPE of forecast vs actual on ≥200 real tool calls from a recorded run; then the decision number: **success-at-fixed-budget** and **cost-per-completed-task at ISO success rate**, with and without Preflight. Report the miss distribution, not just the mean.
6. **Contribution to SIE ecosystem.** `sie-preflight` reference implementation + an MCP tool `cost.forecast(action)` + a cookbook recipe; a small labelled dataset of (action → realised cost) published as an eval fixture.
7. **Breadth.** Every tool-using agent; the abstraction (preflight estimate before an expensive operation) is as general as `EXPLAIN`.
8. **Rubric self-score.** Relevance 24/25 — cost + agent control at the inference layer, priced across tiers. Originality 13/15 — genuinely unoccupied *as a forecast of fan-out*, but must be framed as decision quality to avoid the token-saving penalty. Depth 23/25 — five primitives, MCP tool, dataset.
9. **5-day feasibility.** Risk: forecasting needs **real traces**, which needs the key; mitigate with a local recorded corpus from a mock model first, then re-price on real SIE. Risk: anti-pattern adjacency — every slide must lead with task success, never with "we saved tokens". No Docker.

## 4. ★ Receipts — the inference layer's decision ledger — **59/65**

1. **Name + pitch.** *Receipts*: every model call emits a signed, human-readable record of **why this model** — contract it satisfied, candidates rejected and why, cost, latency, fallback fired — and a verifier that re-checks the receipt against the trace.
2. **The job.** The on-call engineer and the governance reviewer, after an incident. "Why did this answer come from the cheap model?" is unanswerable today: gateways log tokens, not decisions. It hurts during audit and during rollback ("we changed the router and quality moved — which change?").
3. **SIE primitives.** `classify` the intent of the step; `score` all catalogue candidates on declared capability; `extract` the decision features; `generate` the justification sentence; `guard` the tool side; `GET /v1/models` as the candidate universe. **Impossible without a catalogue**: a receipt for a single-model world is a timestamp. The record only means something when it enumerates the **rejected** alternatives and their costs.
4. **Never-been-done.** `routing decision audit` (≥2★) = 16 hits, **zero relevant**; `model selection explainability` (≥2★) = 20 hits, all noise. Nearest real: cost/token telemetry in [bifrost](https://github.com/maximhq/bifrost) 10,164★ / [otari](https://github.com/mozilla-ai/otari) 1,004★, and [gstack](https://github.com/garrytan/gstack) 143,249★ whose receipt is for **commits**, not model calls. Delta: receipts **for model choice**, chained per task, independently verifiable.
5. **Measured proof.** Over N=30 real runs with one deliberately bad routing day: **reconstructability** — fraction of model choices explainable from receipts alone (expect 100% vs 0% baseline); **receipt-verification pass rate** by a second, cheaper model; **time-to-answer** for 3 incident questions, measured by stopwatch. Honest: one receipt that fails verification is reported.
6. **Contribution to SIE ecosystem.** A JSON receipt schema (the shape the ecosystem lacks), an MCP tool `receipt.explain(trace_id)`, a cookbook recipe, and a lint that fails CI when a model call carries no receipt.
7. **Breadth.** Platform: every deployment that routes at all. Governance and debugging are named gateway concerns.
8. **Rubric self-score.** Relevance 23/25 — debugging + governance of model calls, SIE-native. Originality 14/15 — the cell is empty across 36 hits; the commit-receipt analogue proves the *shape* is judged valuable. Depth 22/25 — needs the routing/contract machinery behind it.
9. **5-day feasibility.** Risk: "logging" reads as plumbing — the demo must show a decision *changed* because a receipt disagreed. No Docker. Needs the key for real multi-model receipts; the schema and verifier are local.

## 5. Agreement Oracle — disagreement as the escalation signal — **57/65**

1. **Name + pitch.** *Agreement Oracle*: run 3 cheap specialists on the same input; when they agree, answer at cheap-tier cost; when they disagree, escalate to the frontier model. Publish the calibration curve of "agreement" as a confidence score.
2. **The job.** Whoever operates a cheap-vs-frontier router. Today the escalate/not decision is either a trained preference model (RouteLLM) or nothing; nobody can say what an agreement level *means* in accuracy terms. It hurts because routers are unauditable and fail silently on new task types.
3. **SIE primitives.** `classify` + `score` + one small `generate` as three voters; `encode` similarity between their outputs; entropy across votes as the signal; frontier `generate` only on disagreement. **Impossible without a catalogue**: the entire signal is three *different* models answering the same question cheaply — SIE's heterogeneity is the measurement device.
4. **Never-been-done.** Prior art: [stevenkolawole/Agreement-Based-Cascading](https://github.com/stevenkolawole/Agreement-Based-Cascading) 4★ (TMLR 2025, training-free cascades using agreement); [jersobh/consensus](https://github.com/jersobh/consensus) 7★; [HaruHunab1320/parallax](https://github.com/HaruHunab1320/parallax) 6★; [RouteLLM](https://github.com/lm-sys/RouteLLM) 5,748★. Delta: **runtime agreement as a calibrated abstention signal** with a published reliability curve and cost accounting — the paper does accuracy, not calibration-for-routing; nothing ships it. `multi-model agreement confidence` and `specialist model ensemble routing` both return **0**.
5. **Measured proof.** On a labelled task set: ECE of agreement-as-confidence, escalation rate, and **cost at iso-accuracy vs a RouteLLM-style router baseline**; plus the negative result if voter errors are correlated (likely) — that is the honest slide.
6. **Contribution to SIE ecosystem.** Eval harness `agreement-oracle` + cookbook recipe; the calibration table published as a reusable artifact.
7. **Breadth.** Any cheap-vs-frontier decision; a general confidence primitive.
8. **Rubric self-score.** Relevance 22/25 — model choice and cost, catalogue-native. Originality 12/15 — a 2025 paper already names the mechanism. Depth 23/25 — 3+ models, calibration, harness.
9. **5-day feasibility.** Risk: **correlated specialists** make agreement useless — discover this on day 1 with 3 models on 200 items and pivot fast. No Docker. Needs the key early.

## 6. A Cache That Abstains — semantic cache with a published false-hit rate — **55/65**

1. **Name + pitch.** *A Cache That Abstains*: a semantic cache whose hit is gated by a cheap correctness verifier, not a cosine threshold — and which reports the false-hit rate it is running at.
2. **The job.** Teams that turned a semantic cache off after it served a wrong answer. Today's knob is `similarity_threshold=0.85` picked by vibes; the failure mode is silent and the cost saving is the only visible number.
3. **SIE primitives.** `encode` for near-duplicate retrieval; a cheap `score`/`classify` **verifier** on (query, cached answer) to decide serve-vs-abstain; `extract` to pull the entity/number the query hinges on; per-class threshold calibration. **Impossible without a catalogue**: the verifier has to be cheaper than the answer it protects — only a specialist tier makes gating economical.
4. **Never-been-done.** `semantic cache abstention` = **0**; `semantic cache confidence threshold` = **0**. Base is crowded: [GPTCache](https://github.com/zilliztech/GPTCache) 8,235★, [ModelCache](https://github.com/codefuse-ai/ModelCache) 934★, [bifrost](https://github.com/maximhq/bifrost) 10,164★ — all threshold-only, none publishes a false-hit rate. Delta: **risk-adjusted hit rate** (savings per unit of measured error) instead of raw hit rate.
5. **Measured proof.** On a Q/A set with known answers: **false-hit rate** at fixed risk budget, **net cost saved**, and the threshold-only baseline's false-hit rate at matched savings. Report the abstention rate too.
6. **Contribution to SIE ecosystem.** `sie-semcache` reference impl + `score.py` + cookbook recipe; the calibrated thresholds published per query class.
7. **Breadth.** Every RAG/agent deployment; caching is universal.
8. **Rubric self-score.** Relevance 22/25 — cost + correctness at the inference layer. Originality 12/15 — the base is crowded, the delta is narrow but real (0-hit phrases). Depth 21/25 — verifier + calibration + harness.
9. **5-day feasibility.** Risk: needs ground-truth Q/A; a small real set is enough. No Docker. Needs the key for the verifier.

## 7. Quality Floor — a cascade that defends a violation rate — **54/65**

1. **Name + pitch.** *Quality Floor*: route cheap by default, but carry a **hard per-task-class floor** and publish the measured rate at which it is violated — a defended SLO, not a Pareto curve.
2. **The job.** The person who has to promise "this agent is at least as good as the frontier model on refunds" and cannot. RouteLLM-style routers give an average trade-off; nobody can state a violation rate.
3. **SIE primitives.** cheap `generate` first; specialist `score`/`rerank` verifiers decide acceptance; escalate on failure; `classify` picks the task class whose floor applies. **Impossible without a catalogue**: the floor is only affordable because verification is done by cheap specialists rather than by the frontier model.
4. **Never-been-done.** [RouteLLM](https://github.com/lm-sys/RouteLLM) 5,748★, [FrugalGPT](https://github.com/stanford-futuredata/FrugalGPT) 296★, [CRE-Router](https://github.com/ymoslem/CRE-Router) 4★. `cascade routing quality floor` = **0**; `inference SLO quality` = **0**. Delta: floor as a **measured violation rate with a conformal-style bound**, not a quality-cost curve.
5. **Measured proof.** Violation rate at a 5% target over N tasks; cost at matched violation rate vs the best single model. Report CI width honestly (small N).
6. **Contribution to SIE ecosystem.** Eval harness + recipe; the floor/verifier pairing reusable.
7. **Breadth.** Any quality-sensitive routing decision.
8. **Rubric self-score.** Relevance 21/25; Originality 11/15 (crowded base, empty axis); Depth 22/25.
9. **5-day feasibility.** Needs a labelled quality metric — pick a task with mechanical grading (schema/answer match) to avoid a judge model. Needs key.

## 8. ★ Uncertainty Budget — allocate abstentions across a multi-step task — **50/65**

1. **Name + pitch.** *Uncertainty Budget*: a pipeline is given a fixed number of "I don't know"s; the planner spends them where they buy the most final-answer accuracy.
2. **The job.** Agent designers whose pipelines either always answer (and sometimes lie) or bail at the first doubt. No framework has the concept of an abstention *allowance* allocated across steps.
3. **SIE primitives.** per-step confidence from cheap `classify`/`score` specialists; `rerank` to choose where to spend; `generate` only when confident. **Impossible without a catalogue**: confidence must come from many cheap calibrated specialists, since a single model's self-report is the thing that is unreliable.
4. **Never-been-done.** [AbstentionBench](https://github.com/facebookresearch/AbstentionBench) 101★ is a *benchmark*; [GiulioDER/RE-call](https://github.com/GiulioDER/RE-call) 9★ abstains in memory; [v-zipengling/Abstention-Inflation](https://github.com/v-zipengling/Abstention-Inflation) 16★ shows abstention is often a prompt artifact. No repo allocates an uncertainty budget across steps. `abstention LLM` = 21 hits, none of them this.
5. **Measured proof.** On a multi-step task set with mechanical grading: **answered-accuracy at fixed abstention budget**, plus an ablation that spends the same budget uniformly. Report the placement effect.
6. **Contribution to SIE ecosystem.** Recipe + eval harness for calibrated abstention.
7. **Breadth.** Broad conceptually; weaker as a product story.
8. **Rubric self-score.** Relevance 19/25; Originality 11/15; Depth 20/25.
9. **5-day feasibility.** Risk: the metric is fuzzy and five days is short — only attempt if ideas 1–4 stall.

## 9. Degradation Ladder — failover that proves equivalence — **50/65**

1. **Name + pitch.** *Degradation Ladder*: on 429/503/timeout, walk down capability tiers only as far as the step contract still permits, and **verify** the substitute's output against the contract before accepting it.
2. **The job.** Anyone whose "fallbacks" silently change answer quality.
3. **SIE primitives.** `GET /v1/models` + `score` for substitution fitness; `classify`/`extract` to verify the substitute's output; `guard` at the tool boundary.
4. **Never-been-done.** [bifrost](https://github.com/maximhq/bifrost) 10,164★ fallbacks (blind); [ruby_llm-contract 36★](https://github.com/justi/ruby_llm-contract) (schema only, no equivalence). Delta: **verification of the substitute**, not retry.
5. **Measured proof.** Invalid-output rate on forced failover, with/without verification, over synthetic 429/503 injections.
6. **Contribution.** Folds naturally into idea 1's plugin; ship as a module + recipe.
7. **Breadth.** Medium — a feature, not a field.
8. **Rubric self-score.** Relevance 21/25; Originality 9/15; Depth 20/25.
9. **5-day feasibility.** Cheap, but **do not ship alone** — it is a feature of the Step Contract.

## 10. Guard Calibrator — publish the calibration curve, not the catch rate — **42/65**

1. **Name + pitch.** *Guard Calibrator*: choose guard thresholds per corpus with an explicit false-positive budget and ship the calibration report as a CI artifact.
2. **The job.** Safety reviewers who need a defensible threshold.
3. **SIE primitives.** `classify`/`guard` + `score`; threshold sweep per corpus.
4. **Never-been-done.** Academic prior art exists ([calibration_guard_model](https://github.com/Waffle-Liu/calibration_guard_model) 8★, ICLR'25; [jev-style](https://github.com/lawrence3699/jev-style) 141★; [jev-guardrails](https://github.com/deepansh-saxena/jev-guardrails) 3★), and the headline number is owned by [gstack](https://github.com/garrytan/gstack) 143,249★ (98.1% of 948 destructive commands from 254,322 replayed). Delta: calibration-as-artifact rather than catch rate.
5. **Measured proof.** Catch rate at a fixed FPR budget on a replayed corpus, with the curve.
6. **Contribution.** CI action + recipe.
7. **Breadth.** Narrow.
8. **Rubric self-score.** Relevance 18/25; Originality 6/15 — highest collision risk in this file; Depth 18/25.
9. **5-day feasibility.** Easy, but only as a supporting slide inside idea 1 or 4.

---

## Collision-risk register (checked, not assumed)

| Idea | Nearest prior art | Stars | Verdict |
|---|---|---|---|
| model-swap regression over traces | [OrcaReplay](https://github.com/Continuum-AI-Corp/OrcaReplay) / [Tracely-ai](https://github.com/Jwuthri/Tracely-ai) | 1,269 / 1,118 | **Do not submit** — mechanism owned, twice |
| per-step cost attribution | [agentacct](https://github.com/mikehasa/agentacct) | 752 | **Do not submit** — done |
| guard catch rate | [gstack](https://github.com/garrytan/gstack) | 143,249 | **Do not lead with** — number is taken |
| semantic cache | [GPTCache](https://github.com/zilliztech/GPTCache) / [bifrost](https://github.com/maximhq/bifrost) | 8,235 / 10,164 | safe only on the **abstention** axis |
| cascade routing | [RouteLLM](https://github.com/lm-sys/RouteLLM) / [FrugalGPT](https://github.com/stanford-futuredata/FrugalGPT) | 5,748 / 296 | safe only on the **floor/violation-rate** axis |
| budget enforcement | [bifrost](https://github.com/maximhq/bifrost) / [opensquilla](https://github.com/TokenRhythm/opensquilla) | 10,164 / 7,175 | crowded as a theme **and** an anti-pattern |

## The strongest combination, if the Lead wants one pitch

Ideas **1 + 2** are one shape: *contracts declare a latency/cost/capability envelope; the governor enforces it under cold starts and 429s*. That is a genuine platform ("the inference control plane for agents") and is the only version of this file's material that is both broad and SIE-specific. Risk: 5 days is tight for two subsystems — ship contracts as the product and the governor as the reliability proof.

## What I could not check (honest gaps)

- HN / web corroboration: not run — `web_search`/`web_fetch` are broken here and the budget went to GitHub queries. All claims above are GitHub-API-only.
- Commercial products (Portkey, Helicone, Langfuse, Bifrost Cloud) were **not** re-surveyed; `research/REPORT.md` already covers them — assume per-key/per-org budgets and cost dashboards exist commercially.
- Star thresholds hide small-but-real work: a 12★ repo can be the true prior art. Where a mechanism mattered I read the README (OrcaReplay, chronicle) rather than trusting the description.
