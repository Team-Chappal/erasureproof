# Infer-a-Thon - working context

Source: `Infer-a-Thon_ Problem Statements.md` (Superlinked × GeekRoom).
Full SIE docs mirrored locally: [`sie/llms-full.txt`](sie/llms-full.txt) (1.19 MB, greppable: the entire superlinked.com/llms-full.txt, version v0.11.5, 2026-12-01).

## Deadlines (today = 2026-12-05, Fri)

| When | What |
|---|---|
| **Dec 7** | **Submission deadline.** Build + submit. |
| After Dec 7 | Shortlist announced |
| Dec 12 | Mentoring round for shortlisted teams |
| Dec 20 | Final judging; 5 teams per track |

Two admin deadlines that are easy to miss:
- **Kiro credits RSVP: form opens after Dec 3, closes Dec 5.** $20 Kiro IDE credits; everyone who submits gets them. Must use the email where credits should arrive.
- **$500 SIE grant:** only after passing round 1, request on console Usage page. Not needed to start. Starter credits are $20 on signup (console.superlinked.com).

## Non-negotiables

1. **Every project must use SIE.** No minimum number of models or capabilities. Use SIE Serverless, or self-host from github.com/superlinked/sie. A frontier LLM may be brought alongside.
2. Public repository.
3. **Apache 2.0 or MIT** `LICENSE` file.
4. README contains the exact line: *"Superlinked has permission to republish this project as an example."*
5. **README must start with four lines** - this is how judges compare unrelated projects:
   - **Workflow:** whose job is this, and how is it done today?
   - **Input:** what comes in, and in what form?
   - **Action:** what does your agent produce or change?
   - **Proof:** how do you show it got it right?

Signal about judging: *"A chatbot with a clever prompt won't get far here."* They want an agent that does a real job start-to-finish, on messy real input, and **proves** it worked with a measured number.

## Track 1 - Agentic Businesses in India

Turn messily-arrived input (WhatsApp, phone, paper, mixed languages) into a finished or approval-ready transaction.

Mandatory (checklist):
- Uses SIE.
- ≥ **3 input formats** (text, voice, photo, PDF, bank/UPI export) and **≥ 2 languages**.
- Emits **typed structured records** (amounts, dates, item codes) - not a paragraph.
- **Matches messy names/references** to a catalogue/ledger/policy/customer list **with a confidence score**, and **says so instead of guessing** when it can't match.
- **Makes the call** using rules + history (credit, stock, policy terms, past payments) and explains why.
- **Replies in the other person's language**, a **guard model checks every outbound message**, and **anything committing money waits for human approval**.
- Produces **structured JSON plus the messages sent**.

Demo must show: **5 cases across 3 formats and 2 languages**; 1 messy reference matched correctly; 1 unclear case where it **asks instead of guessing**; 1 case **held back by a rule**; final output + messages.
Also required: **name the closest existing product worldwide** and what yours handles that it doesn't.

Examples: B2B WhatsApp order desk (Maggi 12 wala box → item code); B2C health insurance claim agent (bill line items → policy clause).

## Track 2 - Agentic Engineering

Do real engineering work end-to-end with SIE and prove it worked.

Mandatory (checklist):
- **Something real:** 50,000+ line repo, a running system (local kind/minikube), or real history (PRs, CI runs, issues). Three-file toy repos are explicitly disqualified.
- Uses SIE (retrieval, reranking, classification, extraction, guard, clustering, image understanding, transcription).
- **Does things through tools** - MCP or tool calls to search, edit, run tests, patch, open a PR.
- **Checks its own work:** tests pass / build green / pod healthy. *"'The model said it's fixed' doesn't count as proof."*
- **Doesn't break anything:** allowlist of permitted actions, human approval before changing a system or shared branch, destructive actions blocked, audit log kept.

Demo must show: **3 real cases end to end**; how each was checked; **a measured number** (with vs without SIE, pass rate, triage accuracy, tokens/time to diagnosis); **one unsafe action blocked or one case where it says it isn't sure**.

Examples: Build - code migration agent (Java→Rust, COBOL→Java, Py2→3) with behaviour-capture tests first; Run - SRE incident agent on a local cluster.

## SIE - what it actually is (v0.11.5)

Open-source inference server. **Four primitives: encode · score · extract · generate**, plus OpenAI-compatible surface (`/v1/embeddings`, `/v1/audio/transcriptions`, `/v1/responses`, chat). 150+ models; SIE Serverless serves a subset (catalog filter "On Serverless").

- **Python SDK** `pip install sie-sdk` (0.11.5). **TypeScript SDK** `@superlinked/sie-sdk` (0.11.5, npm). `sie-mcp` 0.11.4 for MCP over streamable HTTP (needs Python 3.12).
- Client: `SIEClient()` reads `SIE_API_KEY` and defaults to Serverless (`https://api.superlinked.com`); or `SIEClient("http://localhost:8080")` against a self-hosted `sie-server`. SDK auto-retries 503/429.
- Serverless realities: **cold start can take minutes** per model (503 `MODEL_LOADING` + `Retry-After`); 429 rate limits; **SIE Relay** may serve generation/extraction during cold start; batch Jobs API for bulk encode; credits metered per GPU-second.

Models confirmed in the catalog, mapped to this problem set:

| Need | Model(s) |
|---|---|
| Speech → text | `openai/whisper-large-v3-turbo` (`audio: true`, also `/v1/audio/transcriptions`) |
| Photo/PDF → Markdown, tables | `PaddlePaddle/PaddleOCR-VL-1.5` (task modes: ocr/table/formula/chart/spotting/seal), `lightonai/LightOnOCR-2-1B`, `zai-org/GLM-OCR`, `opendatalab/MinerU2.5-Pro-…`, `docling` |
| Structured extraction | GLiNER2 schema mode (`output_schema`), Donut (`donut-base-finetuned-cord-v2`), `generate_structured`/`extract_structured` on `Qwen/Qwen3.5-4B` |
| Typed decisions | `superlinked` Joey-1 and d3-mini ("typed decisions from text-only input"), GLiNER2.5 decisions |
| Classification | GLiClass, GLiGuard (GLiNER2 classification) |
| Guard / safety | `Qwen3Guard`, `Qwen/Qwen3Guard-Gen-0.6B`, GLiGuard, `granite-guardian-3.0-2b`, `superlinked/pii-redact`, `urchade/gliner_multi_pii-v1` |
| Translation | MADLAD-400-3B (CTranslate2) |
| Embeddings (multilingual) | `BAAI/bge-m3` (dense + sparse in one call), `Alibaba-NLP/gte-multilingual-base` |
| Reranking | `Qwen/Qwen3-Reranker-0.6B`, `BAAI/bge-reranker-v2-m3` |
| TTS (bonus) | `hexgrad/Kokoro-82M` (English only) |

Gotchas worth knowing before building:
- `strict: true` structured output is only guaranteed when `finish_reason == "stop"`; check it before parsing.
- Tool-call **arguments are not validated** by SIE even with `strict: true` - validate before executing.
- Empty answer + `finish_reason: "length"` usually means `max_tokens` was eaten by reasoning.
- `GET /v1/models` is the ground truth for the catalog **and** capabilities; verify before committing to a model. The brief itself says to check availability and language support.
- Parakeet-TDT speech is 25 **European** languages - not Indic. Whisper is the ASR path for Hindi/Marathi/Tamil/Kannada.

Official SIE reference projects worth stealing structure from: `examples/contract-review-agent` (every call - triage, orchestration, vision, OCR, embeddings, rerank, extraction, text-to-SQL, reasoning, safety guardrail - served by one SIE cluster) and `examples/vision-doc-rag`.

## This machine - verified 2026-12-02

| | |
|---|---|
| OS | Windows (native, no WSL) |
| Node | v26.13.0 ✅ |
| Python | ❌ **not installed** - only the Microsoft Store alias stub. `uv` 0.13.6 ✅ provisions it |
| git | 2.56.0 ✅ |
| Docker / kubectl / kind / minikube / ffmpeg | ❌ absent |
| Outbound network | ✅ works from Node (pypi 200, npm 200, `api.superlinked.com` 401 = reachable, needs key). PowerShell/curl TLS fails under the sandbox (`SEC_E_NO_CREDENTIALS`) - **use Node or uv, not Invoke-WebRequest/curl**. |

Working Python env (sandbox forbids writes outside the workspace, so caches are pinned inside it):
```powershell
$env:UV_CACHE_DIR="$PWD\.uv-cache"; $env:UV_PYTHON_INSTALL_DIR="$PWD\.uv-python"
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe sie-sdk
.\.venv\Scripts\python.exe -c "from sie_sdk import SIEClient; print('ok')"
$env:npm_config_cache="$PWD\.npm-cache"   # for any npm install
```

Consequence: **Track 2's "running system / kind / minikube" example is not buildable here** without installing Docker Desktop + WSL (admin, heavy). Repo-and-history-based Track 2 work is fine.

## Ecosystem landscape - what is already built (originality risk map)

Checked 2026-12-02 against `github.com/superlinked/cookbook` and `github.com/superlinked/sie/tree/main/examples`.

**Cookbook = ~30 one-step *checks*, not agents.** Every recipe is a single narrow operation with persona framing ("Use the same pattern for…"), no state, no approval gate, no transaction, no proof harness:
`finance/check_kyc_documents_against_policy`, `map_financial_statements_to_template`, `insurance/check_invoice_against_claim`, `match_claimed_items_to_receipts`, `create_coverage_brief_for_claim`, `check_call_against_claim_record`, `summarize_claim_for_handover`, `manufacturing/check_delivery_against_po`, `fill_work_order_from_notes`, `retail/check_returned_item_against_sale`, `legal/review_contract_against_playbook`, `sre/match_alerts_to_runbooks`, `draft_postmortem_from_incident_data`, `agentic/fix_laptop_compliance_with_guarded_agent`, `agentic/route_coding_tasks_to_open_models_first`.

Implications:
- **Insurance is the most saturated cookbook domain (5 recipes)** - the B2C insurance-claim example is the worst originality pick.
- Nothing in the cookbook is a stateful multi-turn operator that completes a transaction with a human approval gate and a measured ablation. **That gap is the place to build.**

**SIE examples** (`sie/examples/…`) already occupy several obvious shapes - do not rebuild these:
`guardrails` (prompt/jailbreak screening benchmark), `agentvetter` (scan MCP servers/skills), `agent-action-monitor` / DUSK (gate a hijacked agent's proposed control-plane action against its own behavioural baseline), `incident-status-updates`, `maintenance-triage-agent`, `insurance-claims-agent`, `contract-review-agent`, `prior-authorization-review-agent`, `financial-filing-agent`, `regulatory-rag`, `threat-report-attck-mapper`, `stripe-link-fraud`, `retail-shelf-audit`, `typed-decisions`, `structured-output`, `taxonomy-classification`, `request-routing`, `train-a-router`.

**House style to copy (free credibility):** every Superlinked example ships pinned fixtures, recorded model answers, a `score.py` that **re-derives every number printed in the README**, and often a `verified-run/` directory. Our repo should ship `uv run ep verify` doing the same - it makes our numbers un-fakeable and reads as native to their culture.

## Additional facts from the public announcement

- Prize pool **$1500 / ₹1.5 lakh+**, **one winner per track**, **10 finalists (5 per track)**.
- **Team size 1-4.** Every member registers individually on Luma; if in a team, every member must enter **exactly the same team name**; one member is team lead.
- Announcement says problem statements "go live Dec 5", finalists **Dec 14-15**, finals **Dec 20**. The brief we hold is the authoritative, detailed version (deadline Dec 7).
- Explicit scoring language: *"Use SIE meaningfully. For the Agentic Engineering track, every project should use SIE for at least one supporting capability, rather than relying only on a single embeddings call."* · *"Build beyond basic LLM wrappers."* · *"Originality matters… don't simply reproduce an existing project."*
- Mock APIs and synthetic datasets are explicitly allowed.

## Blockers / decisions outstanding

1. **`SIE_API_KEY`** - not present in the environment. Nothing real can be called until someone signs up at console.superlinked.com and provides it.
2. **Track + workflow choice** (see conversation).
3. **Frontier LLM key** if we want one alongside SIE (planner/reasoner role).
