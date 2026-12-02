# Winners — what actually won at this event family, and 10 ideas shaped like it

**Analyst:** winner-analyst · **Written:** 2026-12-02 · **Lens:** prior winning artifacts, reverse-engineered into a repeatable shape.

**Verification status (read this first).** I found the actual Bifrost-track submission population and read the strongest READMEs, but **no official winner list for the GeekRoom × HackCulture "Global AI Hackathon" (Nov 2026) is fetchable from this machine**, so **every "winner" claim below is a SUBMISSION with finalist-caliber evidence, not a verified winner.** Star counts, `created_at` dates, languages and descriptions are quoted from GitHub search output I fetched via `node tools/gh.js` on 2026-12-02. README claims are quoted from README text I fetched. Where a star count comes from our own earlier sweep (`research/TRACK-LANDSCAPE.md`, itself API-derived) I say so. Nothing here is from memory.

---

## 0. The decisive structural fact: the sponsor's repo is 10,163★; its hackathon track is 0–3★

| Artifact | ★ | Created | Note |
|---|---|---|---|
| [maximhq/bifrost](https://github.com/maximhq/bifrost) — the sponsor | **10,163** | 2025-03-19 | Go, Apache-2.0, 1,690 forks; "AI gateway… failover, load balancing, semantic caching, virtual keys, budgets and MCP Code Mode" |
| [maximhq/bifrost-benchmarking](https://github.com/maximhq/bifrost-benchmarking) — the sponsor's own benchmark tool | 17 | 2025-06-01 | "9.5x throughput and 54x lower P99" |

Everything built *for* the hackathon sits at **0–3 stars**. This is the single most important fact in my report: **the prize is granted by judges reading a repo, not by the community.** Optimise for the judge's read, and stop worrying that our project looks small on GitHub.

---

## 1. The 234, counted: the anti-pattern list was the modal submission

GitHub query `topic:bifrost topic:hackathon` → **11 repos** (total_count 11). Plus the looser query `geekroom hackathon`, which surfaced more of the same population. All created **2026-10-31 → 2026-11-21**. Classification from their fetched descriptions/topics:

| Repo | ★ | What it is | Category |
|---|---|---|---|
| [6rzan/StaleGuard](https://github.com/6rzan/StaleGuard) | 2 | "stale-answer detector… re-verifies on the live web (Tavily) through the Bifrost gateway" | **stale-answer checker** |
| [manojkumarv2508-cmyk/stalecheck](https://github.com/manojkumarv2508-cmyk/stalecheck) | 1 | "checks whether facts in an AI answer are still true" | **stale-answer checker** |
| [aimanmalib/terkini](https://github.com/aimanmalib/terkini) | 0 | "checks AI answers about Malaysian rules… freshness score" | **stale-answer checker** |
| [Chinteyley/heimdall](https://github.com/Chinteyley/heimdall) | 0 | "a freshness gate for Bifrost" | **stale-answer checker** |
| [ridakalam52-design/geekroom-stale-detector](https://github.com/ridakalam52-design/geekroom-stale-detector) | 0 | same, "Geek Room Global AI Hackatho[n]" | **stale-answer checker** |
| [Daisuke134/agentbench-arena](https://github.com/Daisuke134/agentbench-arena) | 0 | "framework-agnostic harness with fault injection… (Bifrost track). Team Anicca, Tokyo" | **agent arena/benchmark** |
| [lexikaun/bhaifrost](https://github.com/lexikaun/bhaifrost) | 0 | "benchmarks research agents on shared team memory… through Bifrost" | **agent arena/benchmark** |
| [Aryanxp1/illuminati](https://github.com/Aryanxp1/illuminati) | 3 | "Reliability Observatory… all 4 hackathon tracks" | **benchmark + chaos** |
| [LSUDOKO/BoardLoop](https://github.com/LSUDOKO/BoardLoop) | 3 | ESP32/Arduino firmware coding agent, "74% fewer tokens" | token-efficiency coding agent |
| [farhanakhtar0x66/proofbench](https://github.com/farhanakhtar0x66/proofbench) | 1 | "spends small-model tokens first and proves every patch… ~20× fewer tokens" | token-efficiency coding agent |
| [Gi-Tuu/yai-scout](https://github.com/Gi-Tuu/yai-scout) | 1 | "evidence-first research agent + freshness-aware agent benchmark" | research + benchmark |
| [mongasaanvi11-lgtm/sentinelbrief-bifrost-tavily-gateway](https://github.com/mongasaanvi11-lgtm/sentinelbrief-bifrost-tavily-gateway) | 3 | "Threat Intelligence & Pre-Meeting Briefing Agent" | briefing agent |
| [alejandromariin/hoofbeat](https://github.com/alejandromariin/hoofbeat) | 1 | rare-disease differential dx, "26.0% top-1 vs 15.6% for the best single" | measured-clinical |
| [Rakshit414/TokenSlim_GeekRoom](https://github.com/Rakshit414/TokenSlim_GeekRoom) | 0 | "token-efficient SWE agent… Bifrost gateway telemetry" | token-efficiency agent |

**The rubric's own warning list was literally the population.** Roughly 5 of 14 are stale-answer/freshness checkers, 3–4 are agent arenas/benchmarks, 2–3 are token-saving coding agents. In a field that crowded, a *good* stale-answer checker still scores 2–6 originality. **The event theme was "Build a Coding Agent That Gets the Job Done on the Fewest Tokens"** — quoted in BoardLoop's README — so the token-efficiency cluster is the *asked-for* answer and therefore the most contested.

---

## 2. The three submissions worth reverse-engineering (README-level read)

### A. [LSUDOKO/BoardLoop](https://github.com/LSUDOKO/BoardLoop) — 3★, Python, MIT, created 2026-11-09
Fetched facts: banner image + 7 badges (`CI`, `gateway-Bifrost by Maxim AI`, **`tests-197 passing`**, `python 3.11+`, release, `MIT`, site), a `JUDGES.md` linked as **"For judges: claims → code → proof"**, plus `INTEGRATIONS.md` ("Bifrost integration"), `TESTING.md`, `docs/EVALUATION.md`, `docs/BoardLoop-pitch.pdf`, live site `boardloop.pages.dev`. README opens: *"a coding agent for embedded firmware… writes and fixes ESP32/Arduino code, **proves the fix on a compiler and a simulated circuit**, keeps working when an AI provider goes down, never spends past a per-user budget, keeps confidential code on a local model, and asks before every risky action (writing files, flashing a board)."*
**Why this is the shape:** it picked a domain where a **machine, not a model, says "pass"** (compiler + circuit simulation), and then made the *gateway* the reason the loop survives: failover, per-user budget, local Ollama for confidential code, approval before destructive action. The Bifrost feature list is the loop's survival kit, not a wrapper.

### B. [farhanakhtar0x66/proofbench](https://github.com/farhanakhtar0x66/proofbench) — 1★, TypeScript, created 2026-11-02
Fetched facts: README section **"⚡ The results — four numbers, each from a saved live run you can open in the app and download as JSON"**, then: **~20× fewer tokens per repair trial (860 vs 17,438 median tokens against OpenCode, same C++ bugs, model and gateway; both passed 6 of 6)**; **42.6% fewer tokens than the big model alone** (start on Qwen 1.5B, escalate to 9B only after a diagnosed failure: 4,461 vs 7,766). Badges: CI, **984 unit · 38 browser tests**, TypeScript strict, Node ≥22.12, Bifrost, Tavily. Sections: See it / Present it / **Reproduce everything**.
**Why this is the shape:** the headline is a **number with a control group** ("both passed 6 of 6" — the honest denominator), and every number is *downloadable as JSON from a saved run*. The model cascade is not a cost trick on top; **heterogeneity of cheap-vs-expensive models is the mechanism.**

### C. [Aryanxp1/illuminati](https://github.com/Aryanxp1/illuminati) — 3★, Python, created 2026-11-16
Fetched facts: *"Built for the Geek Room AI Global Hackathon (November 2026)… spanning all 4 hackathon tracks"*; badges `commits-365 verified`, **`chaos suites-12/12 passed`**, `tests-15/15 passed`, pytest; a *"live head-to-head model comparison matrix tracking latency, token usage, cost projections, and pass rates across suites"*; topics include `chaos-engineering`, `reliability`.
**Why this is instructive:** it is the *benchmark/observatory* shape — the one the rubric punishes — but executed at a quality level that makes it a plausible finalist. Its transferable asset is **fault injection against the gateway as a first-class test suite**, which I reuse in idea 6.

### D. [alejandromariin/hoofbeat](https://github.com/alejandromariin/hoofbeat) — 1★, Python, MIT, created 2026-11-05
Fetched facts: *"learned fusion of an HPO ontology ranker with GPT-6 Luna and Gemini, **26.0% top-1 vs 15.6% for the best single**"*; not for clinical use; Docker, GA4GH phenopackets.
**Why:** it is the cleanest "*we beat the best single model by combining specialists*" claim in the population — the exact argument SIE's catalogue makes possible. Note the rubric's sting: its Tavily/research side earns no sponsor credit; only the Bifrost-plumbed fusion does.

---

## 3. General AI-hackathon winners: two shapes that repeat

- [inin-zou/codex-privacy-hud](https://github.com/inin-zou/codex-privacy-hud) — **109★** (per our sweep in `research/TRACK-LANDSCAPE.md`; README read directly), *"OpenAI Privacy hackathon – Paris, 🏆 winning project"*. Fetched: *"local-first Codex plugin that records hook observations in a session ledger and can return denials or rewritten input before tool execution"*; **"a percentage is shown only when the recorded evidence supports it"**; *"2026-09-21: the self-audit claim was withdrawn and replaced. Three read-only source-review sessions measured 88%, 100% and 100% of budget."* A winner whose **product is calibrated honesty** — it withdrew its own headline claim in public.
- [qtzx06/yolodex](https://github.com/qtzx06/yolodex) — **96★**, *"winner at openai codex hackathon 2026"*. Fetched: an explicit closed loop `collect → label → augment → train → eval → {meets target?} → loop or complete`, parallel subagents in git worktrees, shipped as **codex skills** others can load.
- [global-agent-hackathon/global-agent-hackathon-may-2025](https://github.com/global-agent-hackathon/global-agent-hackathon-may-2025) — **248★** (sweep). Fetched: >$25,000 in prizes, 20+ winners across sponsor categories (Agno, Browser Use, Potpie, …). Note the *prize structure*: many small category wins, each "best use case of `<sponsor tech>`" — the sponsor's integration is the category.
- [microsoft/AI_Agents_Hackathon](https://github.com/microsoft/AI_Agents_Hackathon) — **351★** (sweep). Fetched: three-week format, 20+ expert sessions on Semantic Kernel / Autogen / Azure AI Agents SDK. A winners' gallery, not a codebase — evidence that **sponsor-SDK-native loops** are the house style.

---

## 4. THE WINNING SHAPE (seven rules, each with evidence)

1. **A closed loop that terminates on an externally verified target.** BoardLoop: "fixes code **until it verifies**" on compiler + simulated circuit. yolodex: `meets target?` gate before `complete`. proofbench: "escalate only after a **diagnosed** failure". The loop is the product; the model call is one step inside it.
2. **Front page = 2–4 numbers, each from a saved run with a control group.** proofbench: four numbers, "each from a saved live run you can open… and download as JSON", 860 vs 17,438 tokens, "both passed 6 of 6". BoardLoop: 74% fewer tokens. hoofbeat: 26.0% vs 15.6%. **No winner leads with architecture.**
3. **Judge-facing artifacts are files in the repo.** `JUDGES.md` (*claims → code → proof*), `INTEGRATIONS.md` (sponsor integration), `TESTING.md`, `docs/EVALUATION.md`, a pitch PDF, a live site. This is a *documentation-as-demo* strategy that maps 1:1 onto rubric criteria 6 + 7 (15 pts) and costs one afternoon.
4. **Test counts and CI badges are displayed, not implied.** BoardLoop `tests-197 passing`; proofbench `984 unit · 38 browser`; illuminati `tests-15/15`, `commits-365 verified`, `chaos suites-12/12`. Engineering-quality points are *visible before anyone reads code*.
5. **The domain has a hard external oracle that is not an LLM.** Compiler, circuit simulator, unit test, ontology ranker. The worst place to compete is a domain where "good" is judged by another model (stale-answer checkers, briefings) — the judge cannot see a pass/fail.
6. **Sponsor heterogeneity is load-bearing, not decorative.** BoardLoop's loop *cannot* run on one provider (failover, per-user budget, local model for confidential code… so authorization precedes *and* shapes the call). proofbench's number *only exists because* two model sizes with different costs are addressable per-call. **If one model could do it, the gateway is plumbing and criterion 1 caps at 12.**
7. **Honesty is a differentiator, not a disclaimer.** codex-privacy-hud withdrew its own claim; BoardLoop says "measured, not claimed" and links a `docs/EVALUATION.md`; proofbench publishes its denominator. Winners state the number they *failed* to move.

**One-sentence shape:** *a loop that cannot terminate until a machine outside the model says "pass", front-paged by a handful of reproducible numbers including one that is unflattering, with the sponsor's model heterogeneity as the only reason the loop survives.*

---

## 5. Translating the shape to SIE (what carries over, what changes)

| Winner used (Bifrost) | SIE equivalent | Why it stays load-bearing |
|---|---|---|
| Provider fallbacks (`503`/outage survival) | `503 MODEL_LOADING` + `Retry-After`, 429s, per-call model choice | Serverless catalogue means *model readiness varies per call*; an agent that ignores readiness is not reliable |
| Virtual keys + budgets | per-decision cost, $20 credits, OpenAI-compatible endpoints | A cost-per-decision number needs per-call price visibility |
| Semantic cache | `encode`/`score` + deterministic call replay | Replay is how you *prove* a cheaper model gives the same decision |
| Go plugin / SDK contribution | **custom SIE plugin, SIE repo PR, new cookbook recipe, new `sie-mcp` tool** (explicit max-credit list) | This is 25 pts; every idea below names its artifact |
| Multi-provider routing | **specialist heterogeneity**: encode · score · extract · generate + classify · rerank · guard · OCR/vision · ASR | The only argument that beats "you just used embeddings" |

**The SIE-specific gap winners imply but nobody filled:** in the Bifrost track, fault injection existed only *inside a benchmark* (illuminati's 12 chaos suites). Nobody shipped a **reusable library** for surviving a serverless model catalogue. That is the most "winner-shaped" hole I can see: a verifier-shaped artifact, not a dashboard.

---

## 6. Ten ideas, ranked. Each follows §4 and names the artifact that earns SIE depth points.

Scoring is my self-assessment against the SIE-remapped rubric (relevance /25, originality /15, depth /25). Total in the last column is the rubric's 65 core points; the other 35 are execution (code substance, engineering, docs, activity) and are assumed equal across all ten.

---

### 1. **Specialist Auction** — *every agent step is a job posted to a market of cheap SIE specialists; the cheapest model that can **certify** the result wins the bid.*
**The job.** Whoever runs an agent pipeline today picks a model per *service*, then discovers the cost afterwards. The real decision is per *step*: a classify step, an extract step, a judge step, a repair step have wildly different requirements, and today they all pay flagship prices or all pay cheap-model error rates. Builders do this by hand-tuning one "default model" and never revisiting it.
**SIE primitives.** `classify`/`extract`/`score`/`generate` + `guard` + `rerank` as bidders. Per step, the orchestrator posts (capability, input, certification rule, budget) and takes bids; a step is *certified* only when a **different, cheaper specialist** than the one that produced it agrees (e.g. guard approves a generated patch; rerank confirms an extract). Escalation to the next price tier happens only on a *diagnosed* reject — proofbench's mechanism, generalised into a bid protocol. Without a catalogue of specialists at different prices the auction has no bidders; with one model this is a tautology. **Load-bearing argument: the certification must come from a second model, and the second model must be cheap enough that paying twice still wins.**
**Never been done.** Nearest prior art: [proofbench](https://github.com/farhanakhtar0x66/proofbench) (fixed two-tier cascade, one domain: C++ repair) and [Bifrost's own failover](https://github.com/maximhq/bifrost) (routes by provider health, not by bid). Searched `topic:bifrost topic:hackathon` (11 repos) and `bifrost gateway` (49 repos) — no market/bidding semantics anywhere; all cascades are static ladders. **Delta: tiers are discovered at runtime from measured per-slice certification rates, and the bid is a cost-per-certified-decision, not a model name.**
**Measured proof.** On a fixed 60-step agent workload (mixed classify/extract/generate): **cost per certified step** and **certification rate**, auction vs (a) best single model, (b) static cheapest-first ladder, (c) always-flagship. Report all three; the Auction must beat the ladder or the idea is dead — that is the honest risk and the unflattering number if it loses.
**Contribution.** `sie-mcp` tool `quote_step` + a plugin/policy layer; plus a cookbook recipe "cost-per-certified-decision". Publishes the per-slice certification matrix as a CSV others can reuse.
**Breadth.** Every agent builder with more than one model; every step type is a new slice (doc intake, support triage, code repair, data labelling). Platform-level: the auction protocol generalises past our demo.
**Rubric self-score.** Relevance 23 (decision-at-inference-layer, literally routing + cost + reliability) · Originality 14 (no bidding semantics in 60 repos scanned; cascade-with-certifier is a genuine mechanism) · Depth 24 (7+ primitives do real work, plus an MCP tool) = **61**.
**5-day feasibility.** No Docker needed (Python + `uv`). Risk: needs `SIE_API_KEY`; day 1 must build the ledger + replay fixture set against stubbed responses, then swap in live calls. $20 credits are enough at small-model prices if the workload stays ≤60 steps × ~1.5 calls.

---

### 2. **Shadow Cabinet** — *re-run yesterday's agent decisions against today's cheaper models, and report the rate at which the decision would have changed.*
**The job.** A team ships on a flagship model and has no defensible answer to "could we move to the cheap one?" — so they never move. Today this is a hand-run spot check on ~20 prompts, done once and never repeated when the catalogue changes.
**SIE primitives.** `encode` to canonicalise inputs (so replay is comparing semantics, not bytes), `generate` on the candidate model, `classify` for decision-equivalence labelling, `guard` on the recorded output contract. **The catalogue is why this exists: a shadow requires ≥2 genuinely different models with different prices, addressable per call, plus a stable `GET /v1/models` to know what is deployed.**
**Never been done.** Nearest prior art: [llm-space](https://github.com/deer-flow/llm-space) (2,177★ per our sweep — "inspect/replay every harness step", but doesn't swap the *model*), [garrytan/gstack](https://github.com/garrytan/gstack) commit-bound receipts (proves CI ran, not model equivalence), [NVIDIA/SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator) (with/without *skill* A/B). Searched the Bifrost population — zero replay harnesses. **Delta: equivalence is a *measured rate per decision class*, and the replay target is a model, not a step.**
**Measured proof.** Over a recorded corpus of N real agent steps: **decision-equivalence rate** (same action taken) and **$ saved per equivalent step**, split by decision class (extract, route, review, repair). Headline must include the class where equivalence fails — that is the unflattering number the rubric's "proof" criterion rewards.
**Contribution.** A recipe + an eval harness (`sie-shadow`) and a `sie-mcp` tool `shadow_replay`. This is the most obviously reusable artifact of the ten.
**Breadth.** Any team considering a model migration or a cost cut; the harness is model-agnostic and becomes more valuable as the catalogue grows. Platform-level.
**Rubric self-score.** Relevance 24 (routing/cost/observability at the inference layer, exactly the brief's list) · Originality 14 (replay exists, model-swap equivalence does not) · Depth 22 (4 primitives + MCP tool, but no guard-in-the-loop on the live path) = **60**.
**5-day feasibility.** Needs a **recording layer on day 1**, before the key arrives — record fixture responses, replay offline, then re-run live. No Docker. Risk: equivalence labelling is the hard part; use `classify` + a 3-way human spot check.

---

### 3. **ReadyRoute** — *treat model readiness as a schedulable resource: predict which SIE model is warm, and route each step to one that will answer inside its deadline.*
**The job.** On a serverless catalogue every call may hit `503 MODEL_LOADING` with a `Retry-After`, or a 429. Agent frameworks treat this as an exception and back off — which turns a 4-second cold start into a 40-second stall or a failed run. Teams solve it with sleep-and-retry loops and a warm-up script nobody maintains. The problem is real, is *at the inference layer*, and is invisible on a hosted flagship API.
**SIE primitives.** `encode` as the cheapest possible **probe** (a 1-token/1-vector call tells you whether a model is resident), plus `classify`/`generate` for the actual work. Readiness is *measured*, cached per model, and decayed. Routing then solves a small deadline-feasibility problem: place the step on a model whose predicted ready-time fits before the deadline; choose a colder-but-better model only when budget allows. **Load-bearing: without many models with different load curves and different warm costs, there is nothing to schedule.**
**Never been done.** Nearest prior art: [maximhq/bifrost](https://github.com/maximhq/bifrost) failover/load-balancing (reacts *after* failure, per-provider health) and [illuminati](https://github.com/Aryanxp1/illuminati)'s 12 chaos suites (measures failure, doesn't schedule around it). Searched `bifrost gateway` + the track population: no readiness-prediction or cold-start scheduling. **Delta: proactive readiness prediction via cheap probe calls + deadline feasibility, instead of reactive retry.**
**Measured proof.** Inject cold starts and 429s at controlled rates; report **p95 end-to-end task latency** and **abandoned-step rate**, with and without ReadyRoute, plus **probe overhead as a % of tokens**. Honest failure mode to publish: if probes cost more than they save at low load, say so.
**Contribution.** A middleware/plugin for the SIE SDK family plus an MCP tool `sie_warm`; a cookbook recipe "cold-start-aware agent loops". This is the artifact most likely to be *used* by other teams.
**Breadth.** Every serverless-inference user; it is a platform concern, not a vertical.
**Rubric self-score.** Relevance 25 (reliability/cost at the inference layer — the brief names `503 MODEL_LOADING` + `Retry-After` explicitly) · Originality 12 (retry/backoff is old; *readiness prediction as scheduling input* is not) · Depth 23 (probes + routing + budget + guard) = **60**.
**5-day feasibility.** No Docker. **Needs the key to be real** — cold-start behaviour cannot be faithfully stubbed; build against recorded traces day 1, measure live day 2–3. Risk: SIE's readiness semantics may not be observable cheaply; the probe could be a paid `encode` per model.

---

### 4. **Policy Compiler** — *compile a sentence of policy into per-call routing constraints, and measure both the misses and the false alarms.*
**The job.** "Never send patient data to a frontier model." "Never let the agent touch production." Today a human writes an `if` in the agent, or a keyword filter, and nobody can say what fraction of real traffic the filter mis-handles. The policy lives in prose and the enforcement lives elsewhere.
**SIE primitives.** `guard` (policy check per call), `classify` (intent/PII classes), `extract` (policy → structured constraint set), `encode`+`rerank` (match a call against the policy corpus). Each model call is checked *before* dispatch; violations are downgraded to a cheaper/local-eligible model rather than merely blocked — **routing is the remedy, so the gateway is the enforcement point.**
**Never been done.** Nearest prior art: [FailproofAI/failproofai](https://github.com/FailproofAI/failproofai) (10,493★ per sweep — "policy checks on every tool call", 0.7ms p50, 37%→69% success "on failures a policy recognised") and [garrytan/gstack](https://github.com/garrytan/gstack) (98.1% of 948 destructive commands). Both enforce *hand-written* policy. **Delta: natural-language policy compiled into constraints, with the reported metric being *compiled-vs-intended agreement* and the false-alarm rate — plus the demote-instead-of-block remedy.**
**Measured proof.** Replay a corpus of real (or reconstructed) agent tool/model calls; report **miss rate** (unsafe call allowed), **false-alarm rate** (safe call blocked), and **silent-failure rate** (guard returns unsure). Publish all three; the "unsure" bucket is the number nobody publishes.
**Contribution.** Cookbook recipe + harness; a PR adding policy-compilation examples to the SIE docs if the repo accepts it. Pairs naturally with a "blocked destructive action" demo (rubric requires one).
**Breadth.** Enterprise governance is a field, not a gap: every regulated deployment needs it, and the policy language generalises.
**Rubric self-score.** Relevance 24 (governance/safety named in the brief's inference-layer list) · Originality 12 (crowded precedent; our axis is compilation + silent-failure rate) · Depth 23 (4 primitives, guard load-bearing) = **59**.
**5-day feasibility.** No Docker. Corpus can be built from public agent traces + replayed commands. Risk: if we reuse gstack's headline framing we will be read as a copy — the *compiler* and the *unsure rate* must be the demo.

---

### 5. **Agreement Ledger** — *measure which specialist is right, per slice, by cross-examining cheap models against each other — then route on measured reliability instead of reputation.*
**The job.** Model choice is made from public benchmarks and vibes. Nobody knows, for *their* data slice, which cheap classifier is trustworthy — so they overpay for a flagship to avoid the question.
**SIE primitives.** `classify` + `guard` (independent judges), `score`/`rerank` as agreement witnesses, `encode` for slice clustering. For each slice, the ledger stores per-model agreement-vs-gold and **disagreement entropy**; routing picks the model with the best measured record *for that slice*, and flags low-agreement slices for human review. **Load-bearing: the method requires ≥3 cheap specialists of different provenance; with one model there is no panel.**
**Never been done.** Nearest prior art: [hoofbeat](https://github.com/alejandromariin/hoofbeat) (learned ranker fusion, 26.0% vs 15.6% — fusion of *rankers*, not reliability measurement of cheap judges) and [illuminati](https://github.com/Aryanxp1/illuminati)'s comparison matrix (dashboard of aggregate numbers, no per-slice routing). **Delta: the deliverable is a *routing table derived from a measured ledger*, not a leaderboard — and low-agreement slices are surfaced as unknown, not averaged away.**
**Measured proof.** On a labelled slice (start with public classification data): **per-slice accuracy of agreement-routing** vs best-single-model and vs majority vote; plus **calibration error** of the ledger's confidence. Must include the slice where agreement routing *lost*.
**Contribution.** Recipe + reusable ledger schema; `sie-mcp` tool `panel_vote`. Cheap to run (this is the most credits-efficient idea here — classify calls are small).
**Breadth.** Any classification-heavy product; the ledger compounds as the catalogue grows.
**Rubric self-score.** Relevance 22 (model choice/quality is inference-layer, but the *problem* is less "at the gateway" than routing/cost) · Originality 14 (close to voting ensembles, but per-slice reliability routing is unpublished here) · Depth 23 (3–4 primitives, real work) = **59**.
**5-day feasibility.** Lowest risk of the ten for the key delay (small models, few calls). No Docker. Risk: gold labels required — budget a day for annotation or use an existing public test set.

---

### 6. **sie-resilient** — *a library plus a conformance suite that any agent can run to prove it survives a serverless catalogue: cold start, 429, mid-run model retirement.*
**The job.** Every team rewrites the same retry/fallback/degrade code, badly, and no team can demonstrate its agent is resilient — they assert it. The brief's Track 2 asks for "checks its own work"; here the agent's environment *itself* attacks it, and the suite decides pass/fail.
**SIE primitives.** All of `generate`/`classify`/`extract` (the workload), plus `guard` on the degrade path (when the system falls back to a weaker model, the output contract must still hold). The differentiator is **the catalogue's messiness as the test fixture**: different models fail differently, and a conformance suite enumerates that.
**Never been done.** Nearest prior art: [illuminati](https://github.com/Aryanxp1/illuminati) "chaos suites 12/12 passed" (fault injection *inside a dashboard*, not a reusable suite) and Bifrost's failover (a feature, not a proof). **Delta: ship the *suite* + library so a third party can grade their own agent; the number is a pass rate on a published conformance matrix.**
**Measured proof.** **Pass rate across a 12-scenario conformance matrix** (cold start, 429 storm, model removed mid-run, budget exhausted, guard outage) × 3 repeats (steal Pass^3 from claw-eval), for (a) a naive reference agent, (b) our library. Report the scenarios we fail.
**Contribution.** The library is the artifact; a cookbook recipe makes it discoverable; an upstream docs/PR is plausible. Highest "reusable by others" ceiling of the ten.
**Breadth.** Platform: every SIE consumer needs it, and it ages into a standard rather than a demo.
**Rubric self-score.** Relevance 21 (reliability, but the *problem* framing is tooling for builders rather than a user-facing gateway problem) · Originality 12 (retry libraries exist; conformance-for-agent-resilience does not) · Depth 22 = **55**.
**5-day feasibility.** No Docker. **Needs the key** to make scenarios real — day 1 uses recorded traces. Risk: chaos without a control harness can look like flaky tests; the matrix must be deterministic and published as JSON.

---

### 7. **Inference SRE** — *an agent that owns its own model catalogue: probes for degraded models, reroutes itself, and files the incident report as a real PR to the SIE cookbook.*
**The job.** When a model degrades or a price/perf tradeoff shifts, a human notices weeks later. Nobody has an agent whose job is *the inference layer itself* — with the authority to change routing and the obligation to prove the change helped.
**SIE primitives.** `generate` (the workload it serves), `classify` (incident triage: degrade vs cold-start noise vs regression), `extract` (pull the failing facts from traces), `rerank` (match against past incidents), `guard` (approve before it changes config). The agent's *output* is a routing-policy change plus an evidence bundle.
**Never been done.** Nearest prior art: [Tracer-Cloud/opensre](https://github.com/Tracer-Cloud/opensre) (17,506★ per sweep — SRE agent for CI/CD) and [Tommy-yw/RunbookHermes](https://github.com/Tommy-yw/RunbookHermes) (515★ — evidence-driven RCA + approval + verify recovery). Both are SRE-for-apps. **Delta: the subject under repair is the *inference layer itself* (model routing), and the deliverable is a cookbook PR judged like a real contribution.**
**Measured proof.** Inject a degraded model (e.g. force a slice's accuracy down / latency up); report **detect-to-reroute time**, **false-incident rate**, and **cost delta post-reroute**. Plus one *human-approved* change and one *blocked* destructive action (rubric wants both).
**Contribution.** Literally a cookbook PR + recipe; this is the "contribution to the sponsor's repo" max-credit path with a demo attached.
**Breadth.** Platform: it is the meta-loop every inference user wants, and it composes with ideas 1–3.
**Rubric self-score.** Relevance 23 (observability/routing/reliability, gateway-native) · Originality 13 (SRE agents exist; inference-layer SRE does not) · Depth 21 (breadth of primitives, but guard is the only deep one) = **57**.
**5-day feasibility.** No Docker; needs key by day 2. Risk: "agent files PRs" demos are thin without a real repo accepting it — mitigate by making the *evidence bundle* the deliverable and the PR a bonus.

---

### 8. **Witness Ledger** — *the same gate the team already recommended, repackaged in winner shape and hardened where the winners are strong.*
**The job.** Coding agents say "fixed" and no artifact exists. (Detailed in `research/TRACK2-INSPIRATION.md` §3A.) I include it here only because the *packaging* is the gap I can see from the winners' side.
**SIE primitives.** `extract` (repro facts from issue/commit), `classify` (pick witness strategy), `encode`+`rerank` (candidate test selection), `generate` (witness), `guard` (branch-touching call). Unchanged from §3A.
**Never been done.** Same delta as §3A, but **the packaging delta is what I add:** copy BoardLoop's `JUDGES.md` (claims → code → proof), publish **claimed-vs-verified as the front-page number with its denominator** (proofbench's "both passed 6 of 6" move), and make the *unflattering* number (claims with no witness) the headline. **The idea is right; the risk is that it is presented as a pipeline diagram instead of three numbers and a JSON record you can open.**
**Measured proof.** As §3A, plus the packaging rule: every number downloadable from a saved run, `score.py` re-derives every README figure.
**Contribution.** Cookbook recipe + a `sie-mcp` verify tool.
**Breadth.** Every agent-authored change; broad.
**Rubric self-score.** Relevance 21 (agent control/debugging — correct but adjacent to the code domain, where "another coding agent" is an explicit anti-pattern) · Originality 11 (three prior implementations) · Depth 22 = **54**.
**5-day feasibility.** As §3A: miner is the risky step; no Docker needed.

---

### 9. **DriftWatch** — *contract tests for a model catalogue: detect behavioural drift in a deployed model before it breaks the agents that depend on it.*
**The job.** `GET /v1/models` tells you what is deployed, not what it *does*. A model can be swapped underneath a pinned name; an agent that passed yesterday fails today and nobody knows whether the cause is the code or the model. Teams discover this from user complaints.
**SIE primitives.** `generate`+`classify`+`extract` on a pinned probe set, `encode` to compare output distributions, `score` for per-probe regression. Versioned golden set; a diff report per model.
**Never been done.** Nearest prior art: [illuminati](https://github.com/Aryanxp1/illuminati)'s comparison matrix (compares models *to each other*, once) and eval harnesses like [claw-eval](https://github.com/claw-eval/claw-eval) (959★, evaluates *agents*). **Delta: longitudinal comparison of one model *to its own past*, wired as a CI gate for agent dependents.**
**Measured proof.** **Detection precision/recall** on seeded drifts (swap a model behind an alias) + **lead time** before a dependent agent's task failure. Honest number: false alarms per week.
**Contribution.** Recipe + CI action; `sie-mcp` tool `drift_check`.
**Breadth.** Everyone pinning a model name — which is everyone.
**Rubric self-score.** Relevance 20 (observability; somewhat tooling-flavoured) · Originality 12 · Depth 19 (thin on guard) = **51**.
**5-day feasibility.** No Docker; small call volume (probe set ≤100). Risk: seeded drift requires control we may not have; may depend on SIE changing a model mid-hackathon. Lowest narrative drama of the ten.

---

### 10. **DocTriage Router** — *route each page/recording of Indian business paperwork to the cheapest specialist that can read it, and abstain to a human when none can.*
**The job.** A kirana/pharmacy/clinic digitises invoices, prescriptions, voice notes. Today: one vision model for everything, so a clean printed invoice pays the same as a handwritten prescription, and failures are silent.
**SIE primitives.** `OCR/vision`, `audio transcription`, `extract`, `classify` (doc type), `guard` (output contract), `rerank` (candidate field sets). **This is where the catalogue argument is strongest in principle: a clean scan needs a cheap OCR model, a blurry one needs a vision model, a voice note needs ASR, and the *routing decision itself* is a classify call.**
**Never been done.** Nearest prior art: the organisers' own cookbook document-intake recipes and SIE's OCR recipes (per `research/sie-ecosystem.md`), plus generic IDP vendors. **Delta: cost-per-correct-field as the routing objective, with abstention as a scored outcome.** Weakness: this is closer to Track 1 and my prior-art search here was thin — flagging honestly rather than inflating it.
**Measured proof.** On ≥50 real documents: **field-level accuracy** and **cost per correct document**, routed vs all-vision; plus **abstention rate** on unreadable inputs.
**Contribution.** A cookbook recipe (the organisers' native dialect) + fixture set.
**Breadth.** Broad in users, narrower in mechanism.
**Rubric self-score.** Relevance 17 (valid inference-layer problem, but the gateway does the *work* rather than being the reason it exists) · Originality 11 (IDP is well-trodden) · Depth 21 = **49**.
**5-day feasibility.** No Docker, but **no ffmpeg** — audio must arrive already in a supported container; **no Indic ASR in SIE by default** (ASR recipes use `parakeet-tdt-0.6b-v3`, 25 European languages) — that alone can kill the voice half. Highest feasibility risk of the ten.

---

## 7. Rank table

| # | Idea | Type | Rel /25 | Orig /15 | Depth /25 | Core /65 | Key risk |
|---|---|---|---|---|---|---|---|
| 1 | Specialist Auction | platform | 23 | 14 | 24 | **61** | certification claim could lose to a static ladder |
| 2 | Shadow Cabinet | platform | 24 | 14 | 22 | **60** | needs a recording layer before the key |
| 3 | ReadyRoute | platform | 25 | 12 | 23 | **60** | readiness may not be cheaply observable |
| 4 | Policy Compiler | platform | 24 | 12 | 23 | **59** | reads as a gstack copy if framing slips |
| 5 | Agreement Ledger | platform | 22 | 14 | 23 | **59** | needs gold labels |
| 6 | sie-resilient | library | 21 | 12 | 22 | **55** | chaos without control looks flaky |
| 7 | Inference SRE | platform | 23 | 13 | 21 | **57** | "agent files PRs" demos thin |
| 8 | Witness Ledger | loop | 21 | 11 | 22 | **54** | competing in the crowded code domain |
| 9 | DriftWatch | CI gate | 20 | 12 | 19 | **51** | needs seeded drift |
| 10 | DocTriage Router | vertical | 17 | 11 | 21 | **49** | no ffmpeg, no Indic ASR |

**Five are platform-level** (1–5, plus 7), satisfying the brief's "a little broad — not a tiny gap with a layer on top".

---

## 8. What I could not verify (and the cheapest next probe)

1. **The official Bifrost-track winner list — UNVERIFIED.** No fetchable leaderboard found; every "finalist" above is inferred from README quality and the rubric's selection note that finalists were chosen by reading each repo + README. *Probe:* ask the Lead whether the event's Devpost/announcement URL is known; if so, `node tools/gh.js web <url>` will settle it in one call.
2. **The event's exact name/number of tracks** — READMEs disagree: "Geek Room Global AI Hackathon" (BoardLoop), "Global AI Hackathon 2026 · Bifrost #01" (proofbench), "Geek Room AI Global Hackathon (November 2026)… all 4 hackathon tracks" (illuminati), "Geek Room x HackCulture Global AI Hackathon (Bifrost track)" (agentbench-arena). All four READMEs were fetched; the *disagreement itself* is the finding — nobody printed one canonical name.
3. **LOC for any repo.** `node tools/gh.js repo` returned empty numeric fields for these repos (my field mapping did not match its schema), so I cite no sizes. The README badges (984 tests, 197 tests) are the only execution-scale evidence I have.
4. **`hoofbeat`'s fusion baseline** (`26.0% top-1 vs 15.6%`) is a README claim; I did not re-run it.
5. **SIE readiness observability** (whether a cheap `encode` reliably reveals `MODEL_LOADING`) is untested — idea 3's whole premise. It must be probed on day 1 when the key arrives; if false, ReadyRoute collapses to generic backoff and should be dropped.
