# GAPS — what practitioners are actually complaining about in the agent inference layer

Gap-hunter agent. Written 2026-12-02, late, against a hard stop, so this is **shorter than planned: 6 pains and 8 ideas instead of 10**. Everything below is real and cited; the ideas are ranked by my own rubric estimate at the end.

**Provenance convention:** `(fetched)` = I pulled this myself this session via Node/GitHub API/HN/arXiv and the URL resolves to the page. `(inherited)` = taken from `research/COUNCIL-BRIEF.md`, `research/TRACK2-INSPIRATION.md` or `research/sie-ecosystem.md`, which cite their own sources. I did not re-fetch inherited claims.

Every star/point/comment count below came out of an API response I actually received. Where I quote, the quote is from the fetched body, lightly cleaned of markdown.

---

## 1. Six pains, with the receipt

### P1 — The replay tax: your agent pays twice for the same work, and nobody can see it

The single most expensive open bug in the largest agent-graph runtime:

> "When a tool call takes longer than ~3 minutes on LangGraph Cloud, it gets silently re-dispatched from the last checkpoint while the original is still running. **Both the original and the duplicate complete successfully, resulting in 2-3x redundant work and cost.**"
> — [langchain-ai/langgraph#7417](https://github.com/langchain-ai/langgraph/issues/7417), **open, 89 comments, filed 2026-04-05** (fetched)

Same repo, same shape, different mechanism: [`#8039`](https://github.com/langchain-ai/langgraph/issues/8039) — *"durability="sync": put_writes/put persistence order is unenforced, so post-crash recovery (replay vs re-execute) is host-dependent"* — **open, 55 comments** (fetched). And in the framework layer, [`langchain#40688`](https://github.com/langchain-ai/langchain/issues/40688): *"ToolRetryMiddleware: default settings retry non-idempotent tools on ambiguous transport errors, then ask the model to retry again"* — **open, 11 comments** (fetched). Two independent retriers, one side effect.

The research layer agrees this is unmeasured: [*Measuring Session State Recovery for Crashed LLM Agents*](http://arxiv.org/abs/2612.00477), 2026-11-30 — crash injection on TauBench/AppWorld, because *"which state, and how completely it must be preserved, has not been systematically measured"* (fetched).

**The number:** 2–3× redundant work and cost, triggered at a ~180 s tool-call threshold, published by the runtime vendor's own issue tracker. This is not a rounding error; it is a multiplier on the whole bill.

**Why it survives:** every existing record/replay tool is a *debugger*, not an accounting primitive (see §2). Nobody reconciles "what the run says it spent" against "what actually executed".

---

### P2 — The cap that isn't: budget governance silently fails, so the $20 guard is decorative

> "when you set a budget for a user and they exceed that budget LiteLLM doesn't do anything, they can continue as normal without being rejected. **This can result in incurring massive, unexpected costs.**"
> — [BerriAI/litellm#11083](https://github.com/BerriAI/litellm/issues/11083), **30 comments** (fetched)

Worse than a bug: a *version* regression in the spend control. [`#26672`](https://github.com/BerriAI/litellm/issues/26672) — *"Budget enforcement bypassed in v1.82.3 for key/user max_budget despite spend exceeding max_budget… v1.81.0 in another environment works correctly"* — **open, 21 comments, 2026-04-28** (fetched). And the rate limiter under concurrency: [`#5783`](https://github.com/BerriAI/litellm/issues/5783) — *"Router not respecting TPM limits in concurrent async calls"* — **34 comments** (fetched).

Then the observability that is supposed to catch it is wrong by 2×:

> "Langfuse displays input 17,903 / input_cached_tokens: 17,817 / **total input: 35,720** while the actual usage should be total input: 17,903"
> — [langfuse/langfuse#10592](https://github.com/langfuse/langfuse/issues/10592), **open, 17 comments, 2025-11-20** (fetched)

**The number:** a 2× token overcount in the cost dashboard, and a budget check that stops enforcing across a minor version bump. You cannot govern a cascade you cannot meter.

---

### P3 — Model-choice paralysis, and the router retreat

The most-discussed practitioner post in this space this cycle is an *anti*-router post by a vendor that shipped one:

> "We don't believe in model routing anymore… We launched the Manifest LLM router in March… we deprecated it in June, shutting it down for good on September 1st… After four months of usage across **7000 cloud users**, we saw mixed results and a lot of GitHub issues."
> — [manifest.build/blog/why-we-deprecated-our-llm-router](https://manifest.build/blog/why-we-deprecated-our-llm-router/), **132 points, 86 comments on HN** (fetched)

Two findings in it are load-bearing for us:

1. *"**Complexity cannot be deduced from the prompt alone.** The prompt alone does not contain the whole task; it is just the trigger. A lot of the context that determines complexity is only discovered later through tool calls."*
2. *"**Cache reads are between 75% and 90% cheaper than uncached inputs.** … a cache-aware model router will… ironically, not do it."*

And the human side, verbatim from that HN thread ([item 49126630](https://news.ycombinator.com/item?id=49126630), fetched):

> "who has time to understand the nuances of these models when there's like a new one every week? Also without any view into the training, figuring out what each model is potentially [good at]…"

> "Yeah routers suck, been doing this myself for the best part of a year now and it's really difficult to make it behave."

**The pain:** the engineer is told to pick per-step specialists, given no evidence on which to pick, and the *one* mechanism the industry tried (request-time prompt classification) is now publicly retired. [RouteLLM](https://github.com/lm-sys/RouteLLM) (244 pts, 36 comments, fetched) owns the request-time framing. Nothing answers "which of 40 specialists is sufficient for step 4 of *my* workflow", with evidence.

**This is the seam.** The manifest post kills *classifier* routing. It does not kill *measured* routing — and its own argument ("complexity is only discovered later through tool calls") is an argument for measuring offline on recorded traffic, not at request time. Nobody has published that and reported how often it is wrong.

---

### P4 — Guardrails block the wrong things, and the false-positive rate is unmeasured

Over-refusal is now a research object with a named mechanism: [*Closing the Stage Boundary: Inter-Stage Handoff Repair Reduces Over-Refusal in LLM Intention Analysis*](http://arxiv.org/abs/2612.01915), 2026-12-01 — *"exaggerated refusals stall legitimate tasks… leaving the first-turn non-answering boundary unclosed while referencing the task indirectly induces over-refusal under fixed intentions"* (fetched). A training-free repair is needed because the guard is *structurally* wrong, not badly prompted.

Meanwhile the 2026 tooling response is benchmarks and sandboxes, not production controllers: [SantanderAI/autoguardrails](https://github.com/SantanderAI/autoguardrails) **128★**, [whitecircle/circle-guard-bench](https://github.com/whitecircle/circle-guard-bench) **82★**, [glo26/stepshield](https://github.com/glo26/stepshield) **78★** ("NeurIPS 2026 benchmark for temporal evaluation of… rogue agents") — all fetched.

**The number I could not fetch in time:** the actual FP/FN rates. That absence *is* the gap: for a component that gates every call, no one in this stack publishes "our guard blocks X% of legitimate work". SIE's own claim is a marketing one — Qwen3Guard 4B screening "more accurately" than frontier models and "91% cheaper" ([superlinked.com/guardrails](https://superlinked.com/guardrails), inherited from `research/sie-ecosystem.md` §5) — with no false-positive number attached. That is an opening, not a competitor.

---

### P5 — Cold starts and 429 stampedes make the beautiful cascade collapse at 3 p.m.

Serverless SIE is explicit about the failure mode: `503 MODEL_LOADING` with `Retry-After`, plus 429s, on a `$20` credit (`research/COUNCIL-BRIEF.md` §5, inherited). The research file records the cost in *days*: *"cold starts on unfamiliar models eat a day"* (`research/TRACK2-INSPIRATION.md` §5, inherited). Adjacent evidence of how bad warm-up pathologies get in serving stacks: [vllm#35465](https://github.com/vllm-project/vllm/issues/35465) — *"No available shared memory broadcast block found in 60 seconds"* — **open, 54 comments** (fetched).

And the cost/quality coupling nobody plans for: [*Evaluating KV-Cache Eviction Policies for LLM Agents*](http://arxiv.org/abs/2612.00909), 2026-12-01 — eviction policies *"remove the shared prefix like any other text"*, so a session *"loses the documentation that the agent needs to call its tools"* (fetched). Saving memory silently breaks tool use.

**The pain:** a per-step specialist cascade multiplies the number of *distinct* models in flight, i.e. multiplies cold starts, TPM buckets and 429 surface. Multi-model = multi-failure-domain, and no planner reasons about that.

---

### P6 — Silent non-determinism: you cannot reproduce the run you are debugging

[vllm#54521](https://github.com/vllm-project/vllm/issues/54521) — *"Qwen3.8-Flash-Next: greedy decoding is non-deterministic from persistent_topk in prefill when prompt length nears indexer_budget"* — **open, 50 comments** (fetched). Plus the cost-side mismatch: [langfuse#8020](https://github.com/langfuse/langfuse/issues/8020) — *"Possible Gemini token/cost mismatch"* — **open, 30 comments** (fetched).

**The pain:** a number measured on Monday is not a proof on Wednesday. Any "provably better" claim we ship has to be re-derivable from frozen fixtures, not from a re-run. This constrains every idea below: **pinned recordings, not live calls, in the demo path.**

---

## 2. The crowded ground — what NOT to build (fetched star counts)

I searched the obvious framings. Every one of them is already a small repo, and small repos are what a judge reads as "hackathon staple" (originality 2–6):

| Framing | Nearest existing | ★ | Consequence |
|---|---|---|---|
| Record/replay for agents | [m2dumpling/pawbot](https://github.com/m2dumpling/pawbot) · [AnshKanyadi/culpa](https://github.com/AnshKanyadi/culpa) · [Jarvis2021/agent-vcr](https://github.com/Jarvis2021/agent-vcr) · [arnpal961/retrace](https://github.com/arnpal961/retrace) | 37 · 12 · 7 · 6 | replay-as-debugger is taken; replay-as-*accounting* is not |
| Prompt/model regression CI | [cryer/agent-eval](https://github.com/cryer/agent-eval) · [modelstill/modelstill](https://github.com/modelstill/modelstill) | 28 · 3 | "swap the model, replay the eval suite" is already a product pitch |
| Budget enforcement | [nujovich/hermes-telemetry](https://github.com/nujovich/hermes-telemetry) · [smigolsmigol/llmkit](https://github.com/smigolsmigol/llmkit) | 52 · 15 | budget *alarms* are commodity; budget *proof* is not |
| Guardrail benchmarking | autoguardrails · circle-guard-bench · stepshield | 128 · 82 · 78 | a benchmark is an anti-pattern for us; a *controller* is not |
| Routing | RouteLLM · manifest (retired) | 244 pts · 132 pts | request-time routing is now a *publicly abandoned* idea |

**Read across the table:** every row is single-model-shaped. All of them assume "the model". None assumes **a catalogue of many cheap specialists whose price/capability trade-offs are the design surface**. That is exactly SIE's differentiator (`research/COUNCIL-BRIEF.md` §"What SIE-native means", inherited), and it is why these framings are commodity while a *measured, per-step, priced* policy is not.

---

## 3. Eight ideas, 9-field format

Ranked by my rubric estimate (§4). Ideas 1–4 are platform-level; 5–8 are narrower. I cut two planned ideas (a chargeback reconciler and a token-budget broker) because they scored ≤43 and would have diluted the file.

---

### 1. Floor-First — compile a workflow into the cheapest per-step specialist policy that provably clears a quality floor

**1. Name + pitch.** **Floor-First**: a compiler that takes an SIE workflow, a quality floor and your own recorded traffic, and emits the cheapest per-step model policy — with a certificate stating, per step, how often the cheap choice was wrong.

**2. The job.** Priya, ML platform engineer at a ~40-person insurtech, runs a 9-step document pipeline at 60k docs/month on nine SIE primitives. Today she chooses models the way the HN commenter describes — a new leaderboard every week, no evidence for her own documents. Her VP asks "what happens if we drop to the 0.6B guard on step 4?" and she has no answer that is not vibes. A full manual re-benchmark is a two-week project she will never get.

**3. SIE primitives.** `encode`, `score`, `extract`, `generate`, plus `classify` and `guard`; a rerank tier on the retrieval steps. **Load-bearing test:** the artifact *is* a price/capability map — ≥3 tiers per step at 10–100× price spreads. With one endpoint there is nothing to compile. This is the "catalogue of cheap specialists" thesis turned into an optimizer.

**4. Never-been-done.** Nearest prior art: the retired request-time router ([manifest blog](https://manifest.build/blog/why-we-deprecated-our-llm-router/) — prompt-classifier at request time, killed after 7000 users), [RouteLLM](https://github.com/lm-sys/RouteLLM) (request-time), and Superlinked's own cookbook recipe `agentic/route_coding_tasks_to_open_models_first` (routes coding tasks at runtime, synthetic repo; documented in `research/sie-ecosystem.md` §3, inherited). **Delta, precisely:** (a) decision is made **at compile time from recorded traffic**, not at request time from prompt text — which is the manifest post's own stated reason routers fail; (b) **per step**, not per request; (c) output is a **certificate with a measured false-downgrade rate**, not a routing decision; (d) when no specialist clears the floor the compiler emits `escalate`, an explicit abstain, instead of guessing. I searched `model cascade router fallback` and `prompt regression eval CI` (fetched) and found no compiler that emits a sufficiency certificate.

**5. Measured proof.** 200 recorded items × 9 steps, three arms: all-best-model, uniform-cheapest, Floor-First. Report **pass rate at fixed cost** (the headline: "92% of full-model pass rate at 21% of cost") and **false-downgrade rate** = share of steps where the cheap specialist passed the dev slice but failed the held-out slice. Denominator is explicit, the split is frozen, and `score.py` re-derives every README number from pinned fixtures. Re-run the whole table 3× (claw-eval's Pass^3 trick, from `research/TRACK2-INSPIRATION.md`) because of P6 non-determinism.

**6. Contribution.** A new cookbook recipe (`agentic/compile_a_sufficiency_policy`) + a documented `certificate.json` schema + `sie-mcp` tool `compile_policy` so an agent can ask "what is the cheapest sufficient model for step 4?" + an upstream PR to the cookbook's shared harness. Maximum-credit path per the rubric.

**7. Breadth.** Every one of the ~50 cookbook recipes has this exact question. It is a field (any multi-step SIE workflow), not a gap (one pipeline).

**8. Rubric self-score.** Relevance **24/25** — cost-per-decision at the inference layer, SIE is the reason it exists. Originality **13/15** — the manifest retreat makes "measured, not classified" a fresh and legible thesis; risk that a judge files it under "routing". Depth **24/25** — a compiler, a certificate format, an MCP tool, a recipe, a score script.

**9. 5-day feasibility.** *Risky:* grid size — 9 steps × 3 tiers × 200 items ≈ 5.4k calls; cut to 3 steps × 60 items for the demo and say so. *Needs the key:* everything except the harness and the recorder — build both against pinned fixtures on day 1 (SIE unavailable). *No Docker:* pure Python/Node. *Cold starts:* pre-warm the three surviving models before the recorded run, log the `503 MODEL_LOADING` retries as a measured number rather than hiding them.

---

### 2. Exactly-Once — a semantic idempotency ledger for model calls, so a resumed agent never pays twice

**1. Name + pitch.** **Exactly-Once**: a digest-addressed memo at the model-call boundary that suppresses duplicate inference after a crash or retry, and reports the duplicate spend it prevented — using a cheap specialist to prove two answers are equivalent when a replay lands on a different model.

**2. The job.** Marcus runs agent platform for a 30-person startup: ~3,000 sessions/day on a checkpointed graph runtime. Last month's bill was ~2.3× his model. Traces show duplicate tool+LLM runs after resume, exactly as in langgraph#7417. He cannot tell finance whether the delta is growth or waste, and "retry harder" is his only lever.

**3. SIE primitives.** `encode` (input digest), `score` (answer equivalence across models), `classify` (duplicate cause: crash-replay vs client-retry vs fallback), `guard` (block a non-idempotent tool re-execution). **Load-bearing:** request-hash dedupe is trivial without SIE — equivalence across *different* specialists on a retry is not, and that is precisely what a heterogeneous catalogue creates.

**4. Never-been-done.** Nearest prior art: [pawbot](https://github.com/m2dumpling/pawbot) 37★, [culpa](https://github.com/AnshKanyadi/culpa) 12★, [agent-vcr](https://github.com/Jarvis2021/agent-vcr) 7★, [retrace](https://github.com/arnpal961/retrace) 6★ (all fetched), plus [arXiv 2612.00477](http://arxiv.org/abs/2612.00477) which *measures* recovery but prescribes nothing. **Delta:** all five replay for **debugging or tests**; none enforces exactly-once **execution + billing** semantics, and none detects equivalence across model substitution. The nearest *bug* (langgraph#7417, 2–3× cost) is open, which is our proof the incumbent answer is "live with it".

**5. Measured proof.** Crash-inject 3 real workflows at 20 depths each (kill the process at the model-call boundary, resume). Measure **duplicate calls per session** and **$ wasted**, before/after the ledger. Target: from the published 2–3× to 1.0×, with the suppressed-call count as the fallback number if $ is embarrassing at demo scale.

**6. Contribution.** `dedupe` middleware + `sie-mcp` tool `claim_step` (an agent asks "has this step already been done?") + a cookbook recipe documenting the crash-injection harness. This is the most reusable artifact of the eight.

**7. Breadth.** Every long-running agent on a checkpointed runtime; the bug has 89 comments on it, i.e. an audience already assembled.

**8. Rubric self-score.** Relevance **23/25** — cost and reliability at the inference layer. Originality **14/15** — the only one of the eight where I found no adjacent implementation of the *semantics*. Depth **23/25** — ledger, middleware, crash harness, MCP tool, recipe.

**9. 5-day feasibility.** Best de-risk in the set: hash-level dedupe needs **no SIE key at all**, so the demo exists on day 1 and SIE upgrade is additive. Semantic-equivalence arm needs `score` and is the part to cut if the key is late. Crash injection is `taskkill`/signal + resume, no Docker.

---

### 3. Accuracy Knapsack — spend a fixed accuracy budget where it buys the most correct decisions

**1. Name + pitch.** **Knapsack**: given a hard cost ceiling per item, allocate it across the workflow's steps to maximize end-to-end pass rate — solved from measured per-step cost/accuracy curves, not from a per-request classifier.

**2. The job.** Dana owns evals for a claims-triage product with a contractual 92% accuracy SLA and a hard $0.08/document ceiling. Today the ceiling is enforced by picking a uniformly cheap model everywhere, which fails on the one step that matters (coverage determination) and over-spends on the six that do not. She has per-step numbers and no way to allocate.

**3. SIE primitives.** `score` (per-step correctness), `classify` (step outcome), `extract`/`generate` at multiple tiers, `rerank` on the retrieval step. **Load-bearing:** the knapsack's item values are *model price/accuracy curves*; with one model the problem has no variables.

**4. Never-been-done.** Nearest: RouteLLM (request-level, [244 pts](https://github.com/lm-sys/RouteLLM)), manifest router (retired), Superlinked `train-a-router` example (inherited, one router). **Delta:** this is a **resource-allocation problem over workflow steps**, not a routing decision per request — the optimization target is end-to-end SLA at fixed $, and the output is a spend plan a finance person can sign.

**5. Measured proof.** On 300 items: **pass rate at $0.08** for uniform-cheapest vs uniform-best vs Knapsack. Headline: "same ceiling, +N points of SLA". Curves are fitted on a dev split, reported on held-out, 3 runs each.

**6. Contribution.** Recipe + `budget_plan.json` schema + `sie-mcp` tool `plan_budget`; the per-step curve format is the reusable piece.

**7. Breadth.** Any SIE workflow with a per-item cost ceiling — i.e. all of the finance/insurance/healthcare recipes.

**8. Rubric self-score.** Relevance **24/25**; Originality **12/15** — the *shape* (knapsack) is classical, the *object* (specialist catalogue) is new; Depth **23/25**.

**9. 5-day feasibility.** Needs many calls to fit curves (expensive in time, cheap in credits) — fit on 2 steps only for the demo. Needs the key. No Docker. Risk: fitting three curves with 60 items each is statistically thin; say so and show the confidence interval rather than hiding it.

---

### 4. Verified Escalation — escalate a step to a pricier specialist only when a verifier it cannot argue with fails

**1. Name + pitch.** **Verified Escalation**: every step runs on the cheapest specialist first; a verifier (executable check, or `score` against a pinned reference) decides sufficiency; escalation happens only on verifier failure, and the cost of both failure modes is measured.

**2. The job.** Tomás ships a document-extraction agent to 12 enterprise tenants. He over-provisions the expensive model because a wrong extraction silently corrupts downstream totals and a tenant noticed once. His bill is 6× what it needs to be and he has no defensible way to lower it.

**3. SIE primitives.** `extract` (cheap tier), `score`/`rerank` (verifier), `guard` (final check), `generate` (expensive tier, escalation only). **Load-bearing:** the ladder needs real tiers with a real price gap, and the verifier needs a cheap second opinion — both are catalogue properties.

**4. Never-been-done.** Nearest: RouteLLM / FrugalGPT-style cascades and Superlinked's coding-routing recipe (which uses *tests* as the verifier for coding only). **Delta:** a **domain-general verifier interface** (executable OR semantic, pluggable per step) + measured **both-sided** error: cost of a wrong-cheap accept vs cost of an unnecessary escalation. Published cascades report one side.

**5. Measured proof.** 200 documents: escalation rate, accuracy, and $/document vs always-expensive and always-cheap; plus the **wrong-cheap-accept rate** (the number that sells it).

**6. Contribution.** Recipe + a `verifier` protocol others can implement + `sie-mcp` tool `verify_step`.

**7. Breadth.** Every extraction/classification pipeline in the cookbook (healthcare referrals, insurance invoices, KYC) — the escalation economics are the same.

**8. Rubric self-score.** Relevance **23/25**; Originality **11/15** — cascade-with-check is a known shape, the both-sided error measurement is the delta; Depth **22/25**.

**9. 5-day feasibility.** Low risk, high call count. The verifier for a document pipeline must be built by hand per domain — pick one domain (invoices) and one verifier, resist generalizing.

---

### 5. Swap Canary — block a model-alias change unless production-shaped traffic still passes

**1. Name + pitch.** **Swap Canary**: before any model alias changes, shadow-replay the last N *recorded production requests* through the new model and refuse the promotion unless per-step pass rates hold — reporting what would have broken.

**2. The job.** A platform engineer gets a "model updated" notice on a Tuesday and has two options: ship blind, or re-run an eval suite that no longer matches production. [agent-eval](https://github.com/cryer/agent-eval) (28★, fetched) exists because this is real; it replays *eval suites*, not last week's traffic.

**3. SIE primitives.** `score` (answer equivalence old-vs-new), `classify` (change type), `guard` (block), `encode` (dedupe corpus). Load-bearing: equivalence must be judged by a model cheap enough to run on the whole corpus — only a specialist catalogue makes that affordable.

**4. Never-been-done.** Nearest: agent-eval 28★, NVIDIA/SkillEvaluator (4,764★, from `research/TRACK2-INSPIRATION.md`, inherited), the retired manifest router's "behavior consistency" complaint. **Delta:** corpus is **recorded production traffic per step**, the gate is **blocking**, and the reported number is **would-have-broken count**, not a pass rate.

**5. Measured proof.** Record 500 real requests; swap to a different specialist; report would-have-broken steps and % — and deliberately include one bad swap to prove the gate fires.

**6. Contribution.** Recipe + a `canary` GitHub Action + `sie-mcp` tool `canary_swap`.

**7. Breadth.** Anyone running a pinned alias in production — a field, though a narrow one.

**8. Rubric self-score.** Relevance **22/25**; Originality **9/15** — closest to the crowded "regression CI" row; Depth **20/25**.

**9. 5-day feasibility.** Needs a corpus we must generate ourselves (we have no production traffic) — synthesizing it weakens the claim. Demo risk: medium.

---

### 6. Refusal SLO — a guard tuned to a measured false-block budget, not to a vibe

**1. Name + pitch.** **Refusal SLO**: measure every guard's false-block and false-pass rate on a labelled corpus, tune it to an explicit refusal budget per workflow, and report the business cost of over-blocking.

**2. The job.** A support-automation lead is told the guard "blocks 4% of legitimate tickets"; nobody can say which 4%, or what they cost in escalated human hours. Over-refusal is now a documented research failure mode ([arXiv 2612.01915](http://arxiv.org/abs/2612.01915), fetched) and the tooling response is benchmarks ([autoguardrails](https://github.com/SantanderAI/autoguardrails) 128★, [circle-guard-bench](https://github.com/whitecircle/circle-guard-bench) 82★, [stepshield](https://github.com/glo26/stepshield) 78★ — fetched), not a production controller.

**3. SIE primitives.** `guard` (the thing under test, multiple sizes: 4B vs 0.6B), `classify` (failure taxonomy), `score` (severity). Load-bearing: tuning is a **sweep across guard sizes/prices** — one guard endpoint gives no curve.

**4. Never-been-done.** The three benchmarks above measure model capability in a sandbox; **delta:** a per-workflow `refusal_budget` controller that outputs a threshold + the FP/FN it accepts, and reports the human cost of the FP. SIE publishes "91% cheaper" and no false-positive figure (`research/sie-ecosystem.md` §5, inherited) — that absence is the opening.

**5. Measured proof.** FP/FN rates for two guard sizes on a labelled corpus (reuse the organiser's `examples/guardrails` benchmark — inherited, `research/sie-ecosystem.md` §6) + cost-of-over-blocking. Re-derive in `score.py`.

**6. Contribution.** Recipe + `guard_slo.json` + a `sie-mcp` tool `tune_guard`; a genuine upstream contribution if the FP numbers land in their benchmark's format.

**7. Breadth.** Every recipe with `guard` in it — 5+ domains, high.

**8. Rubric self-score.** Relevance **22/25**; Originality **10/15** — benchmark-adjacent, but the controller framing is distinct; Depth **21/25**.

**9. 5-day feasibility.** Needs labelled data; the organiser's own benchmark is the honest source, but using their corpus invites a "we've seen this" reaction. Needs key. Low demo risk.

---

### 7. Cold-Start Choreographer — schedule a multi-specialist workflow around the models' warmth

**1. Name + pitch.** **Warm-Start**: a planner that orders/batches a workflow's steps to hide `503 MODEL_LOADING` and absorb 429s, with per-model token buckets and retries that never duplicate non-idempotent work.

**2. The job.** Whoever runs the first SIE pipeline in production watched a 430 s recipe become 12 minutes at 3 p.m. — cold starts and 429s (`research/COUNCIL-BRIEF.md` §5; `research/TRACK2-INSPIRATION.md` §5, inherited). Today the fix is manual: pre-warm by hand, sleep-retry, hope.

**3. SIE primitives.** The *scheduling* of `encode`/`extract`/`generate`/`classify` across a DAG; load-bearing because a single-model stack has one cold start, a catalogue has ten, and their warm-up costs compete for the same GPU pool.

**4. Never-been-done.** Nearest: SIE's own "Why SIE" measurement recipes (cold starts, GPU packing — inherited) *measure* the problem; nothing *plans* around it. Delta: an executed plan with measured p95 before/after.

**5. Measured proof.** p95 wall time and 429/503 counts for one 200-item run, unplanned vs planned; count of `503 MODEL_LOADING` absorbed vs surfaced.

**6. Contribution.** Recipe + scheduler library + `sie-mcp` tool `warm`; the retry-safety rules are reusable.

**7. Breadth.** Every serverless SIE deployment — real but infrastructure-flavoured.

**8. Rubric self-score.** Relevance **22/25**; Originality **10/15**; Depth **18/25** — hard to make vivid in five minutes.

**9. 5-day feasibility.** Cold starts are non-deterministic (P6) and the demo environment may be warm for the judges — the number may refuse to be reproducible. Highest risk of an embarrassing demo of the eight.

---

### 8. Decision Ledger — a trace that records the models you rejected, so a human can adjudicate a model choice

**1. Name + pitch.** **Decision Ledger**: every step records the candidates considered, their prices, the verifier verdict, the rejected alternative and the policy version — an audit record a human can actually adjudicate.

**2. The job.** An on-call engineer at 2 a.m. sees a wrong answer and a trace of raw model calls. `langfuse`/`phoenix`-style traces show *what was called*, never *what was rejected or why*; and the cost view is already 2× wrong ([langfuse#10592](https://github.com/langfuse/langfuse/issues/10592), fetched). She cannot answer "was this cheap model's output ever checked?"

**3. SIE primitives.** `encode`/`score` (candidate comparison), `classify` (verdict), `guard` (recorded, not enforced). Load-bearing weakly — this is the least SIE-native of the eight.

**4. Never-been-done.** Delta over Langfuse/Phoenix/OpenLLMetry: rejected alternatives + verifier verdict + policy digest per step. Honest assessment: closest to "a better trace", therefore closest to a thin layer.

**5. Measured proof.** Time-to-adjudicate on 5 injected regressions, with and without the ledger (human-measured, small n — weak).

**6. Contribution.** Open schema + SDK hook + `sie-mcp` tool `explain_step`.

**7. Breadth.** All agents. But observability is the most crowded category in the list.

**8. Rubric self-score.** Relevance **20/25**; Originality **8/15**; Depth **19/25**.

**9. 5-day feasibility.** Easy to build, hard to prove. Only worth it as a *component* of idea 1 or 2, not as the project.

---

## 4. Ranking and the bet

| # | Idea | Rel /25 | Orig /15 | Depth /25 | Total | Shape |
|---|---|---|---|---|---|---|
| 1 | **Floor-First** (sufficiency compiler) | 24 | 13 | 24 | **61** | platform |
| 2 | **Exactly-Once** (semantic idempotency ledger) | 23 | 14 | 23 | **60** | platform |
| 3 | **Accuracy Knapsack** | 24 | 12 | 23 | **59** | platform |
| 4 | **Verified Escalation** | 23 | 11 | 22 | **56** | platform |
| 5 | **Refusal SLO** | 22 | 10 | 21 | **53** | controller |
| 6 | **Swap Canary** | 22 | 9 | 20 | **51** | tool |
| 7 | **Warm-Start** | 22 | 10 | 18 | **50** | infra |
| 8 | **Decision Ledger** | 20 | 8 | 19 | **47** | component |

**The bet: Floor-First.** It is the only idea where (a) SIE is *unavoidable* rather than convenient — the artifact is a price/capability map over many specialists, so a one-model stack cannot express the problem; (b) the pain is documented by a vendor publicly retiring the previous answer, with the reason ("complexity cannot be deduced from the prompt alone") being an argument *for* our mechanism; (c) it produces the number the brief demands — pass rate at fixed cost — and a second number nobody publishes, the **false-downgrade rate**; (d) the output (a certificate + an MCP tool + a recipe) is exactly the maximum-credit contribution path in the rubric, not a thin UI.

**The hedge if the key never arrives:** Exactly-Once. Its hash-level dedupe demo needs no SIE key, its prior bug is open with 89 comments, and its number (2–3× reclaimed) is published by the incumbent, which makes it hard to dispute. If SIE provisioning slips past day 2, switch to it.

**One warning I would put in front of the team:** do not pitch idea 1 as "a router". The manifest post has taken that word. Pitch it as a **compiler that refuses to route unless the evidence clears the floor**, and lead with the false-downgrade rate.

---

## 5. What I did not verify (honest gaps)

- **Guardrail FP/FN numbers.** I have the mechanism (arXiv 2612.01915) and the benchmark repos, but no published rate. P4's headline number is missing and must be measured, not cited.
- **429-storm rates for SIE specifically.** The brief states the failure modes; I found no external rate data. Any number we publish there is ours.
- **arXiv abstract truncation.** I fetched abstracts of 2612.00477 / 2612.00909 / 2612.01915 / 2612.01783, but the API text was cut before the numeric results in 2612.01915, so I cite its mechanism without its numbers rather than inventing them.
- **No search of Reddit/Discourse.** Time ran out. Two pains (guardrails, cold start) therefore lean on GitHub + arXiv + vendor blog rather than forum voice.
- **Two planned ideas were cut** for score reasons, not for lack of support: a multi-tenant duplicate-spend reconciler (43) and a step-level budget broker with human check-in from [langchain#40444](https://github.com/langchain-ai/langchain/issues/40444) (40).
