# SIE / Superlinked ecosystem prior art

Researched 2026-12-02 against live sources. This is the *organiser's own* prior art, which matters more than any other: it is what the judges will compare us against.

Sources: `github.com/superlinked/cookbook` (README + recipes), `github.com/superlinked/sie/tree/main/examples`, `superlinked.com/guardrails`, `superlinked.com/llms-full.txt` (v0.11.5).

---

## 1. The doctrine: "Workflow or agent?"

The cookbook README states the organisers' architecture philosophy explicitly. This is the single most useful paragraph I found, because it tells us what they consider a *correct* agent:

> Most recipes here are workflows: Python picks every step and calls a small model where a step needs one, so the same input takes the same steps, the cost per item is known up front, and a batch of thousands runs overnight with nobody watching. An agent is different: a large model picks its next step in a loop, calling tools as it goes. We use one only where a workflow can't do the job:
>
> - **Someone is at the screen, asking and replying.** Each question depends on the last answer, and the person checks every answer before anything is sent.
> - **Nobody can write the steps down, but code can check the result.** The agent works out the steps; a verifier it can't argue with, often the workflow itself, checks what it found.
> - **The workflow gets an input it wasn't built for.** It hands that case to an agent overnight, code checks the agent's work, and the result goes to a person's queue in the morning.
>
> If you can write the steps down and the job repeats, build a workflow. If you can do neither, a person keeps the job.

**Consequences for us:**
- A "fully autonomous agent that does everything" is against their stated doctrine and will read as naive.
- The winning shape is **a deterministic workflow with a checked agent escalation** — exactly their cases 1 and 2.
- Case 2 is literally *"a verifier it can't argue with"*. Any candidate idea whose proof is an executable check is aligned with their philosophy, not merely tolerated by it.
- Four workflows ship an extra `agent.py` beside `recipe.py` for the jobs the workflow can't do, each calling the workflow as a tool: `finance/check_kyc_documents_against_policy`, `finance/alert_on_counterparty_news`, `legal/review_contract_against_playbook`, `insurance/check_invoice_against_claim`. **Copy this two-file structure** (`recipe.py` + `agent.py`) — it signals fluency with their idiom.

## 2. Cookbook census (12 domains, ~50 recipes)

Each recipe = **one job-step**, with its own `pyproject.toml`/`uv.lock`, runnable standalone. Published per-recipe SIE call counts and warm run times (measured 2–4 Nov 2026 on SIE Serverless).

| Domain | Recipes | What they cover |
|---|---|---|
| Legal | 5 | clause checks, playbook review, document indexing, redaction log, citation checking |
| Healthcare | 5 | faxed referrals, outside notes, pseudonymisation, clinical guidance search, internal paper drafting |
| Insurance | 5 | recorded call vs claim record, invoice vs claim, claimed items vs receipts, coverage brief, handover summary |
| Finance | 5 | statement mapping, KYC vs policy, counterparty news alerts, filing Q&A, case summary with sources |
| E-commerce | 5 | taxonomy categorisation, catalog matching, photo tagging, multimodal search, filtered rerank |
| Retail | 3 | shelf photo check, returned item vs sale, customer email routing |
| Manufacturing | 4 | work-order from notes, delivery vs PO, manual Q&A, assembly photo check |
| SRE | 4 | alert→runbook match, alert routing, postmortem drafting, log redaction |
| Security | 4 | phishing triage, prompt screening, threat-report triage, detection gaps |
| Agentic | 5 | bill-complaint diagnosis, unusual-log triage, laptop compliance fix, **coding-task routing**, applicant screening via MCP |
| Fine-tuning | 1 | fine-tune a GLiClass decision model on 100 rows |
| Personal | 2 | **messages → calendar/payments/replies**, keep a fact sheet current from notes |
| Why SIE | 6 | measurement recipes (cold starts, GPU packing, when renting a GPU pays off) |

## 3. The two most dangerous overlaps for our candidate ideas

### Track 2 — `agentic/route_coding_tasks_to_open_models_first` ("Send each coding task to the cheapest model that passes its tests")

Shape: *"Steps unknown, result checked: the tests."* Models: Claude Opus 5.5 (agent loop), GLiNER2.5-Decide, Qwen3.8-27B-FP8. 78 SIE calls, 398 s. Synthetic repo "Ledgerline" with 15 issues; every task also run through Claude alone as a baseline.

It already says, in print:

> **Something has to decide when a task is done, and it can't be the model.** A model that says "done" is the least useful signal you have. The tests are better, but only as good as what they test.

> the review step is the expensive one. A cheap model that gets the tests passing with wrong code doesn't save anything once a reviewer has to find the mistake.

**Verdict:** the *thesis* ("tests, not the model's word, decide done") is already published by the organiser as a recipe. We cannot present that as our novel insight. What the recipe does **not** do:
- It runs on a **synthetic** repo with hand-written issues, not real history.
- Its goal is **routing** (which model level), not repair quality.
- It does not **measure the gap between claimed and verified** across cases; it reports pass/fail per task.
- It has no ground truth from reverted real bug-fix commits.
- It has no safety layer (injection, allowlist, approval), no audit trail.

So any Track 2 project must differentiate on **real history + an explicitly measured lie-rate**, not on "we use tests to verify". That distinction is real but must be stated loudly, or a judge who knows the cookbook will say "that's the routing recipe with extra steps."

### Track 1 — `personal/turn_messages_into_actions` ("Turn messages into calendar holds, payments, replies and to-dos")

Shape: speech-to-text + OCR on voice memos/paper bills → two models find the action and details → Python checks dates against the calendar and payees → **Jordan approves the list** → actions happen. Models: parakeet-tdt-0.6b-v3, LightOnOCR-3-4B, GLiNER2.5-Decide, gliner2-large-v1. 30 SIE calls, 11 s.

This is structurally the same skeleton as a Track 1 submission: messy multimodal input → typed actions → deterministic checks → human approval → execution. **It is in the cookbook, so judges know it.**

**Verdict:** the *consumer* version of the shape is taken. What it does not do:
- No ledger arithmetic: no invoice allocation, no partial payments, no deductions, no ageing, no reconciliation totals.
- No Indian payment rails (no UPI/UTR), no Tally, no GST.
- **English only** — its ASR is `parakeet-tdt-0.6b-v3`, which is a 25-**European**-language model.
- No multi-party collections follow-up, no credit terms, no write-off authority limits.

## 4. Domain gaps in the organiser's own catalog (verified by absence)

- **No receivables / payment reconciliation recipe.** Finance covers statements, KYC, news, filings and case summaries — never "which invoice did this payment settle". Retail's `check_returned_item_against_sale` is the closest thing and is single-item scoped.
- **No Indian-language anything.** Every ASR recipe uses `parakeet-tdt-0.6b-v3` (European languages). Every OCR recipe is English-document oriented. There is no Hindi/Marathi/Tamil content in the catalog.
- **No WhatsApp channel** anywhere.
- **No collections/negotiation loop** (follow-up tone, escalation, promise-to-pay).
- **No code migration, no flaky-test triage, no incident-response agent** beyond alert→runbook matching and postmortem drafting.
- **No real-repo evaluation** in the agentic recipes; all data is synthetic or public datasets.

## 5. What the catalog proves is *feasible* (copy these, don't reinvent)

Confirmed production model lineups — these are what actually run in their recipes:

| Job | Models actually used |
|---|---|
| Speech → text | `parakeet-tdt-0.6b-v3` (**European only**), `openai/whisper-large-v3-turbo` (for Indic) |
| Scan → Markdown | `LightOnOCR-3-4B`, `GLM-OCR`, `docling` |
| Field extraction | `gliner2-large-v1`, `gliner-relex-large-v1.0`, `NuNER_Zero`, Donut |
| Typed decisions | `GLiNER2.5-Decide` |
| Classification | `GLiClass edge v3.0`, `GLiGuard` |
| Guard / safety | `Qwen3Guard-Gen-4B`, `Qwen3Guard-Gen-0.6B`, `pii-redact` |
| Embeddings | `Qwen3-Embedding-4B`, `bge-m3`, `siglip-so400m-patch14-384`, ColQwen3 |
| Reranking | `Qwen3-Reranker-4B`, `bge-reranker-v2-m3` |
| Generation (hosted) | `Qwen3.8-27B-FP8` |
| Detection | `grounding-dino-base`, `sam3` |

**Cost/scale datapoints** (published, warm): a 5-case insurance-style pipeline ≈ 30–50 SIE calls ≈ 45–90 s. The heaviest agentic recipe is 78 calls / 398 s. So a demo of 5 Track-1 cases is on the order of 150–250 SIE calls and a few minutes of GPU time — **the $20 of starter credits is not the binding constraint**, provided we cache and replay.

Guard quality, published: Qwen3Guard 4B is claimed to screen prompts more accurately than "GPT-6.1 Sol" and "91% cheaper" (vendor claim, `superlinked.com/guardrails`).

## 6. Official example projects (separate from the cookbook)

`sie/examples/` contains ~55 folders. Ones that could collide with a naive submission:
`guardrails` (prompt-screening benchmark with a `score.py` that re-derives the README table), `agentvetter` (scan MCP servers/skills), `agent-action-monitor`/DUSK (gate a hijacked agent's proposed control-plane action against its own behavioural baseline — Docker Compose, self-hosted SIE), `incident-status-updates`, `maintenance-triage-agent`, `insurance-claims-agent`, `contract-review-agent`, `prior-authorization-review-agent`, `financial-filing-agent`, `typed-decisions`, `structured-output`, `taxonomy-classification`, `train-a-router`, `rag-params-finder`, `retrieval-ablation`, `stripe-link-fraud`, `coding-agent-claude-code`/`-codex`/`-opencode`.

**House style to copy:** pinned fixtures + recorded model answers + a `score.py` that re-derives every number printed in the README + a `verified-run/` directory. Our repo should ship `make verify` doing the same.

## 7. Community adoption is thin

GitHub search `superlinked` (≥20 stars) returns only 6 repos. Most relevant: `neural-maze/realtime-phone-agents-course` (1,126★, FastRTC + Superlinked + Twilio realtime voice agents) and `itsdecodingai/llm-twin-course` (4,420★). Nothing echoes our two candidate ideas. `superlinked/VectorHub` (536★) is explicitly marked deprecated in favour of SIE.

Meaning: there is no large body of third-party SIE projects to compete with, and little precedent to hide behind. Judges will be comparing us to Superlinked's own output.
