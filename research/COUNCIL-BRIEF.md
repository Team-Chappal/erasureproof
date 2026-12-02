# Council brief — idea generation for Infer-a-Thon Track 2

Read this fully before doing anything. It is the single shared definition of "good" for every agent in this council.

## The situation

We are one team in **Infer-a-Thon** (Superlinked × GeekRoom), Track 2 (Agentic Engineering), deadline **2026-12-07**. Earlier we placed **rank 6 of 350** in a GeekRoom hackathon and did not win. The post-mortem given to us: the judges wanted **something never done before by anyone**, **proof it works and is better than what exists**, **something genuinely required**, and **a little broad — not a tiny gap with a layer on top**.

The judging rubric from that previous event (Bifrost Track, GeekRoom) is reproduced below. GeekRoom keeps the rubric identical between events and only swaps the sponsor's technology. So the sponsor technology is now **SIE (Superlinked Inference Engine)** where it used to be Bifrost. Translate every "Bifrost" into "SIE".

## The rubric, remapped to SIE (100 pts, plus penalties)

| # | Criterion | Pts | What they rewarded (Bifrost wording) | SIE translation |
|---|---|---|---|---|
| 1 | Use-case relevance | **25** | "solves a problem that lives at the gateway: cost, routing, reliability, governance, safety, agent control or debugging. Bifrost should be the reason the project exists, not plumbing." 22-25 = gateway-native problem (new plugin capability, traffic/cost/safety control); 15-20 = valid problem where the gateway does real work; 9-12 = gateway in a supporting role; 2-8 = core value is something the sponsor isn't actually needed for. | Problem lives at the **inference layer**: model choice/routing, cost, latency, reliability (serverless cold start `503 MODEL_LOADING` + `Retry-After`, 429s), governance (guard, PII), safety, **agent control**, debugging/observability of model calls. SIE must be *why the project exists*. |
| 2 | Originality | 15 | "Compared against all 234 submissions. Very common themes (stale-answer checkers, generic agent arenas, token-saving coding agents) score 2-6; distinct ideas score 10-15." | Same. Assume 200+ submissions. Anything that smells like a hackathon staple scores 2-6. |
| 3 | Integration depth | **25** | "Model calls actually go through Bifrost and its features are used; **most credit for a custom Bifrost plugin or a contribution to Bifrost itself**." Features named: fallbacks, virtual keys, budgets, semantic cache, MCP, plugins, multi-provider routing, Go plugin, SDK. | Calls actually go through SIE. Depth = several primitives doing real work (encode/score/extract/generate + guard/classify/rerank, audio, OCR, MCP). **Maximum credit for a custom SIE plugin, a contribution to the SIE repo, a new cookbook recipe, or a new MCP tool.** |
| 4 | Problem-statement fit | 5 | addresses the chosen statement | Must visibly be a Track 2 project ("a real job… check its own work… a number you measured"). |
| 5 | Code substance | 10 | LOC and file count, excluding dependencies | thousands of lines, many files, not a single notebook |
| 6 | Engineering quality | 10 | automated tests, CI, Docker, `.env.example`, license | same. Note: our machine has **no Docker**, so a Dockerfile can be written and reviewed but not executed locally — still required for points. |
| 7 | Documentation | 5 | README depth, explains sponsor usage | README must have the four required lines (Workflow / Input / Action / Proof) and explain SIE usage. |
| 8 | Development activity | 5 | commits/contributors **spread over several days**, new repo | No bulk upload; first commit must be **on/after the hackathon start** (pre-existing repo = −3). |

**Penalties:** committed real API key −5 · repo started before the hackathon −3 · `.env` or dependency folders committed −2 each. **Automatic zero:** private/deleted repo, or unmodified copy of the sponsor's repo.

## Hard constraints from the SIE track statement (non-negotiable)

Track 2 requires: (a) the work is a **real thing** — a repo of 50,000+ lines, **real history (PRs, CI runs, issues)**, or a running system; (b) **SIE is used**; (c) a **tools/MCP layer** the agent works through; (d) the agent **checks its own work** (tests pass / build green / pod healthy) — "the model said it's fixed" is explicitly not proof; (e) safety: allowlist, human approval before touching a shared branch/system, destructive actions blocked, everything logged.

Demo needs: **3 real cases**, how it was checked, **a measured number with and without our SIE models** (pass rate, triage accuracy, tokens, time — anything honest), and one unsafe action blocked or one honest uncertainty.

## Our environment (do not plan around unavailable things)

Windows native. **No Docker, no WSL, no kubectl, no ffmpeg.** Node v26, Python 3.12 via uv, git, `gh` CLI. GitHub token available; internet only through `node tools/gh.js` and Node's `fetch` — the `web_search` / `web_fetch` tools are broken here, and PowerShell's `curl`/`Invoke-WebRequest` cannot do TLS. `SIE_API_KEY` is **not yet provisioned**, so nothing can call SIE yet; design must survive that for the first day.

## SIE capability map (v0.11.5)

Primitives: **encode · score · extract · generate**, plus specialist models for classify, rerank, guard, OCR/vision, audio transcription. OpenAI-compatible `/v1/embeddings`, `/v1/responses`, `/v1/audio/transcriptions`; `GET /v1/models` is ground truth for what's deployed. Serverless: cold starts, 429s, $20 credits. Python `sie-sdk` and TS `@superlinked/sie-sdk`; `sie-mcp` MCP server.

## Anti-patterns — instant low originality scores

- Stale-answer checker / fact-checker / "briefing" agent
- Generic agent arena, benchmark leaderboard, or eval dashboard with no new capability
- **Token-saving coding agent** (explicitly named as common)
- Another coding agent that fixes issues, another PR reviewer, another RAG chatbot, another WhatsApp/UPI/Tally bot
- "We used embeddings to match things" — that is plumbing, scored 2-8 on relevance
- A thin layer over an existing OSS project with a UI on top

## What "SIE-native" means (criterion 1 + 3 = 50 pts)

An idea qualifies only if you can answer: **what is impossible, or unaffordable, without a catalogue of cheap specialist models?** SIE's real differentiator is *many small specialist models with different costs/latencies/capabilities*, addressable per-call. Ideas that treat it as "one embeddings endpoint" are plumbing. Ideas that exploit **heterogeneity of models** — routing, cascades, fallbacks, budgets, agreement between specialists, cost-per-decision — are gateway-native.

## Required output per idea (use exactly these fields)

1. **Name** + one-line pitch
2. **The job** — whose job is this, done how today, and why it hurts
3. **SIE primitives** — which, and what makes this impossible without a specialist catalogue (the load-bearing argument)
4. **Never-been-done claim** — nearest prior art by name + URL, and the precise delta. If you cannot find prior art, say what you searched.
5. **Measured proof** — the number, and exactly how it is computed on which data
6. **Contribution to the SIE ecosystem** — plugin / recipe / MCP tool / eval harness / upstream PR
7. **Breadth** — how many users or use cases, and why it is a field not a gap
8. **Rubric self-score** — relevance /25, originality /15, depth /25, with one sentence each
9. **5-day feasibility** — what is risky, what needs Docker (forbidden), what needs the API key

## Research rules

Cite a URL for every factual claim. Star counts and repo descriptions only from API output you fetched, never from memory. Prefer primary sources (papers, repo READMEs, docs). Budget: about 25–30 tool calls, then write your file even if incomplete — a partial file beats a lost turn. Every agent writes to its **own assigned file only**.

## Files you may read for context (already researched, do not redo)

`Infer-a-Thon_ Problem Statements.md` (the brief) · `research/sie-ecosystem.md` (the organisers' cookbook) · `research/TRACK-LANDSCAPE.md` (350-repo sweep of both tracks) · `research/TRACK2-INSPIRATION.md` (mechanism-level prior art, the three walls) · `research/REPORT.md` (commercial products + the two decisive papers).
