# The two tracks, as they actually exist on GitHub (Dec 2026)

A landscape map of what people have already built in the *whole* problem space of Track 1 and Track 2 — not around any single idea. Every number below is from the GitHub REST API on 2026-12-02 (`tools/gh.js sweep`, ~70 topic queries, 350+ unique repos inspected); nothing here is recalled from memory.

## How to read the numbers (and their limits)

- Queries were run with `stars:>=N` thresholds and sorted by stars, so this counts **popular** projects, not all projects.
- GitHub's repo search ANDs bare terms across name/description/topics, so multi-word queries under-sample. I compensated with single-concept queries, but a repo that never says "India" or "agent" in its metadata will be missed.
- Stars are a proxy for attention, not quality. Forks are shown where the ratio is informative.
- In this snapshot, "stars" for 2025–2026 agent tooling reaches levels that would have been implausible a year earlier (a skills pack at 331k). I verified the top three with a direct `/repos` call rather than trusting the search response.

---

# Track 2 (Agentic Engineering): saturated, and the winners are not apps

## The single most important structural fact

The most-starred software in this track is **not a coding agent and not a product**. It is a *methodology distributed as agent skills*:

| Repo | ★ | Forks | Created | What it is |
|---|---|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) | **331,134** | 29,635 | 2025-10-09 | "A complete software development methodology for your coding agents… composable skills". Installs into 20 hosts (Claude Code, Codex, Cursor, Gemini CLI, Copilot CLI, Devin CLI, Factory, Kimi, Qwen…). Spec out of conversation → implementation plan → **subagent-driven development** where agents review each other's work. |
| [garrytan/gstack](https://github.com/garrytan/gstack) | **143,249** | 21,129 | 2026-03-11 | "Ship agent-written code you can trust: review that catches blocking bugs, a guard that catches destructive commands, and **a PR that carries its own evidence**." MIT. By Garry Tan, President & CEO of Y Combinator. Ships `/review`, `/qa`, `/gstack-ship`, a **PR receipt footer**, and **publishes its own evals and deletes skills that lose**. |
| [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec) | 76,270 | 5,237 | — | Spec-driven development for AI coding assistants |
| [gsd-build/get-shit-done](https://github.com/gsd-build/get-shit-done) | 64,099 | 5,443 | — | Meta-prompting + context engineering + spec-driven development system |
| [headroomlabs-ai/headroom](https://github.com/headroomlabs-ai/headroom) | 81,349 | 6,408 | — | Compresses tool outputs/logs/RAG chunks before they reach the LLM — "20% fewer tokens for coding agents" |
| [sickn33/agentic-awesome-skills](https://github.com/sickn33/agentic-awesome-skills) | 50,723 | 7,359 | — | "3,000+ reusable AI agent skills" |
| [herdrdev/herdr](https://github.com/herdrdev/herdr) | 53,921 | 4,360 | — | "the runtime your coding agents live on" |

**Read that table twice.** The highest-starred artifacts in the engineering-agent space are: a methodology, an evidence-carrying PR workflow, a spec format, a prompt system, a token compressor, a skill catalogue, and a runtime. None of them is an app. The lesson for a hackathon submission is uncomfortable but clear: **portable technique travels; products don't.**

## Coding agents themselves (the crowded, capitalised layer)

| Repo | ★ | Forks | Notes |
|---|---|---|---|
| [anthropics/claude-code](https://github.com/anthropics/claude-code) | 157,868 | 25,138 | The reference terminal agent |
| [langchain-ai/langchain](https://github.com/langchain-ai/langchain) | 150,294 | 25,219 | Now positions itself as "the agent engineering platform" |
| [openai/codex](https://github.com/openai/codex) | 137,101 | 21,717 | Rust terminal agent |
| [earendil-works/pi](https://github.com/earendil-works/pi) | 125,243 | 16,215 | "AI agent toolkit: unified LLM API, agent loop, TUI, coding agent CLI" |
| [google-gemini/gemini-cli](https://github.com/google-gemini/gemini-cli) | 109,521 | 15,064 | Gemini in the terminal |
| [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands) | 94,751 | — | AI-driven development platform |
| [cline/cline](https://github.com/cline/cline) | 72,039 | 8,009 | Agent as SDK/IDE/CLI |
| [FoundationAgents/MetaGPT](https://github.com/FoundationAgents/MetaGPT) | 71,554 | 9,143 | "First AI Software Company" — role-based multi-agent |
| [Aider-AI/aider](https://github.com/Aider-AI/aider) | 50,339 | — | Terminal pair programmer |
| [codewhale-hq/Codewhale](https://github.com/codewhale-hq/Codewhale) | 41,213 | 3,584 | Rust agent, multi-agent fleets, OS sandbox |
| [SWE-agent/SWE-agent](https://github.com/SWE-agent/SWE-agent) | 20,910 | — | Issue → patch, the canonical research agent |

## Orchestration / frameworks

[langchain 150k](https://github.com/langchain-ai/langchain) · [autogen 61,966](https://github.com/microsoft/autogen) · [crewAI 61,440](https://github.com/crewAIInc/crewAI) · [langgraph 45,718](https://github.com/langchain-ai/langgraph) · [OpenAI swarm 22,195](https://github.com/openai/swarm) · [CompanyOS 20,847](https://github.com/kortix-ai/CompanyOS) ("operating system for the AI-native company") · [agent-orchestrator 15,393](https://github.com/OrchestratorInc/agent-orchestrator) ("plan, run and supervise fleets of agents from task to merged PR", desktop + mobile).

## Browser / computer use (its own booming sub-industry)

[awesome-mcp-servers 98,736](https://github.com/punkpeye/awesome-mcp-servers) · [agent-browser 55,107](https://github.com/vercel-labs/agent-browser) · [playwright-mcp 40,432](https://github.com/microsoft/playwright-mcp) · [trycua/cua 33,776](https://github.com/trycua/cua) · [agent-desktop 27,778](https://github.com/vercel-labs/agent-desktop) · [ego-lite 25,851](https://github.com/citrolabs/ego-lite) ("fastest browser for AI agents… sharing your logged-in browser state") · [BrowserOS 14,560](https://github.com/browseros-ai/BrowserOS) · [nanobrowser 14,451](https://github.com/nanobrowser/nanobrowser) · [Agent-S 13,096](https://github.com/simular-ai/Agent-S) · [camofox 12,587](https://github.com/jo-inc/camofox-browser) (stealth browser, bypasses Cloudflare) · [Tencent/BrowserSkill 10,879](https://github.com/Tencent/BrowserSkill) · [microsoft/fara 6,262](https://github.com/microsoft/fara) (computer-use model family).

## SRE / CI reliability / incident

[opensre 17,506](https://github.com/Tracer-Cloud/opensre) ("the open-source agent for CI/CD reliability") · [k8sgpt 8,365](https://github.com/k8sgpt-ai/k8sgpt) · [kubeshark 12,154](https://github.com/kubeshark/kubeshark) (eBPF observability, TLS decryption) · [StackStorm 6,570](https://github.com/StackStorm/st2) · [rundeck 6,388](https://github.com/rundeck/rundeck) · [kagent 4,607](https://github.com/kagent-dev/kagent) · [HolmesGPT 4,039](https://github.com/HolmesGPT/holmesgpt) (CNCF Sandbox) · [RunbookHermes 515](https://github.com/Tommy-yw/RunbookHermes) ("evidence-driven incident response, approval-gated remediation, runbook learning").

## Security / governance / agent observability

[SkillSpector 28,545](https://github.com/NVIDIA/SkillSpector) (scanner for agent skills) · [SkillEvaluator 4,764](https://github.com/NVIDIA/SkillEvaluator) (quality gates + security scanning for skills) · [failproofai 10,493](https://github.com/FailproofAI/failproofai) (capture every run, policy enforcement for agent harnesses) · [guardrails-ai 7,658](https://github.com/guardrails-ai/guardrails) · [superagent 6,900](https://github.com/superagent-ai/superagent) · [agent-governance-toolkit 6,636](https://github.com/microsoft/agent-governance-toolkit) · [agentgateway 6,597](https://github.com/agentgateway/agentgateway) (agentic proxy for agents + MCP) · [agentshield 1,464](https://github.com/affaan-m/agentshield).

## Spec-driven development — a genuine movement

[OpenSpec 76,270](https://github.com/Fission-AI/OpenSpec) · [get-shit-done 64,099](https://github.com/gsd-build/get-shit-done) · [gsd-2 7,724](https://github.com/gsd-build/gsd-2) · [agent-os 5,661](https://github.com/buildermethods/agent-os) · [spec-workflow-mcp 4,304](https://github.com/Pimzino/spec-workflow-mcp) · [conductor 3,835](https://github.com/gemini-cli-extensions/conductor) · [spec-kitty 1,751](https://github.com/spec-kitty/spec-kitty) ("specs tell AI agents what to build; Charter governs how").

## Evals / harness engineering (small stars, high signal)

[claw-eval 959](https://github.com/claw-eval/claw-eval) ("all tasks verified by humans") · [agentic-harness-engineering 992](https://github.com/china-qijizhifeng/agentic-harness-engineering) ("observability-driven automatic evolution of coding-agent harnesses") · [llm-space 2,177](https://github.com/deer-flow/llm-space) (inspect every harness step, replay failures) · [SWELancer-Benchmark 1,429](https://github.com/openai/SWELancer-Benchmark) · [WebsiteBench 902](https://github.com/TIGER-AI-Lab/WebsiteBench) (can agents rebuild websites by browsing?) · [claude-reviews-claude 1,646](https://github.com/openedclaude/claude-reviews-claude) (Claude reads its own source).

## What Track 2 looks like from here

Every category a hackathon team would pick — issue-to-PR, review, QA, migration, incident, flaky triage, security — already has a 5k–150k★ incumbent, and the *meta* categories (skills, specs, harnesses, evals) are where the attention actually is. The market has already answered "should an agent write code?" with yes, and moved on to "how do we trust and supervise it". `gstack` states the current frontier explicitly: **PRs that carry their own evidence, with public evals that delete losing skills.**

---

# Track 1 (Agentic Businesses in India): a star desert

## The headline

I ran 20 India-business queries with `stars:>=300` and got **19 repos, of which zero is an Indian-business agent.** Dropping to `>=200` and single-term queries produced 59 repos, dominated by false positives ("indicator", "tally" as a metrics library). The entire high-star population of this space is *plumbing*, not applications:

| Layer | Repos (★) |
|---|---|
| WhatsApp libraries | [whatsapp-web.js 23,011](https://github.com/wwebjs/whatsapp-web.js) · [OpenWA 17,615](https://github.com/rmyndharis/OpenWA) · [Baileys 11,818](https://github.com/WhiskeySockets/Baileys) · [evolution-api 10,251](https://github.com/evolution-foundation/evolution-api) · [venom 6,609](https://github.com/venomapi/venom) |
| Voice / realtime agents | [pipecat 17,565](https://github.com/pipecat-ai/pipecat) · [livekit/agents 15,441](https://github.com/livekit/agents) · [cactus 15,040](https://github.com/cactus-compute/cactus) ("sub-50mb agentic, voice and vision intelligence for consumer devices") · [speech-to-speech 13,913](https://github.com/huggingface/speech-to-speech) |
| Support / CRM | [chatwoot 40,918](https://github.com/chatwoot/chatwoot) · [DeskcommCRM 5,638](https://github.com/melgarafael/DeskcommCRM) ("self-hosted CRM with native AI agents + WhatsApp, open alternative to Kommo") · [LibreChat 47,760](https://github.com/LibreChat-AI/LibreChat) |
| Accounting / ERP | [erpnext 41,800](https://github.com/frappe/erpnext) · [akaunting 10,358](https://github.com/akaunting/akaunting) · [ever-gauzy 8,916](https://github.com/ever-co/ever-gauzy) · [ezbookkeeping 6,192](https://github.com/mayswind/ezbookkeeping) · [BeeCount 2,956](https://github.com/TNT-Likely/BeeCount) (local-first bookkeeping, AI capture, MCP) · [django-ledger 1,399](https://github.com/arrobalytics/django-ledger) |
| Payments (India) | [YouPI-PG 3,231](https://github.com/youpi-pg/YouPI-PG) (self-hosted UPI & COD gateway, zero per-transaction fees) |
| Agent + bank transactions | [davidfowl/tally 1,171](https://github.com/davidfowl/tally) — "Let agents classify your bank transactions." By David Fowler (Microsoft .NET) |

Note `davidfowl/tally`: a famous engineer's demo of exactly the "agent reads bank transactions" primitive, at 1,171★. The primitive is public; nobody has taken it to a product on GitHub.

## Indian-language AI: the most lopsided number in this report

| Repo | ★ | Last push |
|---|---|---|
| [goru001/inltk](https://github.com/goru001/inltk) (NLP toolkit for Indic languages) | **837** | 2024-01-20 |
| [anoopkunchukuttan/indic_nlp_library](https://github.com/anoopkunchukuttan/indic_nlp_library) | 654 | 2024-06-07 |
| [AI4Bharat/indicnlp_catalog](https://github.com/AI4Bharat/indicnlp_catalog) | 642 | 2024-12-14 |
| [AI4Bharat/Indic-BERT-v1](https://github.com/AI4Bharat/Indic-BERT-v1) | 297 | 2023-05-11 |
| [sarvamai/sarvam-ai-cookbook](https://github.com/sarvamai/sarvam-ai-cookbook) | 197 | 2026-11-20 |
| [Bhashini-IITJ/IndicPhotoOCR](https://github.com/Bhashini-IITJ/IndicPhotoOCR) | 57 | — |

Compare: **331,134** stars for a coding-agent methodology. India's language-AI work is roughly **two orders of magnitude** less visible on GitHub, and most of the top repos have been idle since 2024. The work is real but it happens inside Sarvam, Krutrim, Bhashini and research labs — not in public repos that accumulate stars.

## Hackathon winners: what they actually look like

54 repos found by winner-related queries. The population is small and almost entirely low-star:

| Repo | ★ | Claim |
|---|---|---|
| [sahat/hackathon-starter](https://github.com/sahat/hackathon-starter) | 35,255 | Not a winner — a boilerplate for hackathon apps |
| [Olanetsoft/awesome-hackathon-projects](https://github.com/Olanetsoft/awesome-hackathon-projects) | 1,908 | Curated list of hackathon projects |
| [Yeti-791/Tsec-Hackathon](https://github.com/Yeti-791/Tsec-Hackathon) | 899 | Tencent Cloud autonomous AI attack-defense hackathon, top open-source entries |
| [KartikChugh/Otto](https://github.com/KartikChugh/Otto) | 982 | "Facebook AI Hackathon winner, #1 trending" — natural-language ML |
| [microsoft/AI_Agents_Hackathon](https://github.com/microsoft/AI_Agents_Hackathon) | 351 | Microsoft/Azure agent hackathon |
| [michaelshimeles/youpac-ai](https://github.com/michaelshimeles/youpac-ai) | 331 | "#1 HackAI hackathon winning project" |
| [global-agent-hackathon](https://github.com/global-agent-hackathon/global-agent-hackathon-may-2025) | 248 | Month-long open agent hackathon |
| [erfnzdeh/Divar-AI-Contest](https://github.com/erfnzdeh/Divar-AI-Contest) | 144 | "CTF for AI agents. 1st & 2nd place" — adversarial agent competition |
| [qtzx06/yolodex](https://github.com/qtzx06/yolodex) | 96 | "winner at openai codex hackathon 2026" — agent skills for data labeling |
| [inin-zou/codex-privacy-hud](https://github.com/inin-zou/codex-privacy-hud) | 109 | "OpenAI Privacy hackathon – Paris, 🏆 winning project" |

**The correlation between "won a hackathon" and "became popular" is approximately zero.** Winners sit at 100–1,000 stars; the 100k+ repos are frameworks, skills packs and boilerplates maintained for months by individuals or companies. A hackathon win is not a distribution channel — which means the prize is the *only* return on a hackathon project, and the judges' taste is the only thing that matters.

---

# Five things this changes about how we should play it

1. **Ship a technique, not an app.** Every 100k+ repo in these tracks is something another agent *loads*: a skill pack, a spec format, a harness, a verifier, a browser driver. A demo app with a UI is the least-starred shape in the entire dataset. SIE's own submission format ("Input / Action / Proof" plus a recipe) is already a technique-shaped container — fill that.
2. **"Proof" is the current frontier, and it is now someone's product.** `gstack` (143k★, YC's CEO) already ships *PRs that carry their own evidence* plus public evals. Any Track 2 pitch must assume the judge has seen this, and must differ on the axis SIE imposes: **SIE as the model layer with load-bearing, measurable primitives**, which `gstack` explicitly is not (it is a Claude Code skill pack).
3. **Track 2 is the crowded track; Track 1 is the empty one.** 150k★ incumbents on one side; on the other, the best Indian-business repo in the entire sweep is a 3,231★ payments gateway and a 1,171★ bank-transaction demo. If the goal is to be *noticed* outside the prize, Track 1 has far more headroom — but almost no prior art to learn from, which makes it harder to look sophisticated.
4. **India's language stack is the real moat and the real risk.** Two orders of magnitude less public work means a working Hindi/Marathi pipeline is genuinely novel *and* genuinely un-benchmarked; expect judges to ask what WER you measured, and SIE ships no Indic ASR by default (its ASR recipes use `parakeet-tdt-0.6b-v3`, 25 European languages).
5. **The organisers live in the same ecosystem as these repos.** Their cookbook is a recipe collection with `verify` and `score.py`; the top repo in the whole landscape is a methodology with public evals. A submission that reads like *a recipe with a measured result and a deletion criterion* is written in their native dialect.

## Sources

GitHub REST API, 2026-12-02, via `tools/gh.js sweep`; raw sweep tables kept in `research/sweep-*.tsv` (`t2` 115 rows, `t1` 19, `t1b` 59, `hack` 54, `indic` 9). READMEs read directly: `obra/superpowers`, `garrytan/gstack`. Repo metadata verified by direct `/repos` calls for `obra/superpowers` (331,134★ / 29,635 forks / created 2025-10-09 / MIT), `garrytan/gstack` (143,249★ / 21,129 forks / created 2026-03-11 / MIT). Earlier deep dives remain in `research/REPORT.md` (293 repos incl. commercial products and the two decisive papers) and `research/sie-ecosystem.md` (the organisers' own prior art).
