# Prior art: what is already built in these two tracks

Researched 2026-12-02 for Infer-a-Thon (Superlinked × GeekRoom, deadline 2026-12-07). Star counts, dates and descriptions below come from live GitHub API responses captured on 2026-12-02; paper abstracts are quoted from arXiv. Anything I could not read at the source is marked **UNVERIFIED**.

Companion file: `research/sie-ecosystem.md` covers the organisers' own prior art (cookbook + examples), which is the benchmark that actually matters.

## How this was gathered (and its limits)

- GitHub REST API through `tools/gh.js`: ~40 saved searches, 273 unique repositories recovered, 79 READMEs/pages read.
- Primary sources only: repo READMEs, arXiv abstract pages, vendor pages. No aggregator write-ups.
- Two background research agents died mid-task (no output); I recovered their cached API responses and finished the synthesis directly. Coverage is therefore **broad but not exhaustive**: I did not crawl the Play Store, LinkedIn, Product Hunt, or paid-product internals, and I could not call SIE (no API key yet), so the SIE feasibility claims rest on the cookbook's published model lineups rather than my own runs.

---

# Track 1 — Agentic Businesses in India

## Headline

The *shape* of a Track 1 submission is already public — several times, from other hackathons — but **none of those attempts became a product** (every one has single-digit or double-digit stars). Meanwhile the real Indian products (Tally, Vyapar, Zoho, Khatabook, Zamp, Nanonets, Docsumo) attack the same job through bank feeds, PDFs and ERP integrations, **not** through WhatsApp text + Hindi voice notes + payment-app screenshots. The unoccupied cell is narrow and specific; the "nobody has thought of this" framing is false.

## Open source, by sub-problem

### WhatsApp as the channel (mature, commodity — do not build this yourself)

| Repo | Stars | Pushed | What it actually does |
|---|---|---|---|
| [wwebjs/whatsapp-web.js](https://github.com/wwebjs/whatsapp-web.js) | 23,011 | 2026-11-29 | Node client over WhatsApp Web; the de-facto community library |
| [WhiskeySockets/Baileys](https://github.com/WhiskeySockets/Baileys) | 11,818 | 2026-12-01 | Socket-based TypeScript WhatsApp Web API |
| [evolution-foundation/evolution-api](https://github.com/evolution-foundation/evolution-api) | 10,250 | 2026-11-23 | Open-source WhatsApp integration API |
| [devlikeapro/waha](https://github.com/devlikeapro/waha) | 7,980 | 2026-12-02 | WhatsApp HTTP API, multiple engines |
| [venomapi/venom](https://github.com/venomapi/venom) | 6,609 | 2026-09-09 | JS WhatsApp bot engine |
| [rmyndharis/OpenWA](https://github.com/rmyndharis/OpenWA) | 17,613 | 2026-12-02 | Self-hosted WhatsApp API gateway |
| [aldinokemal/go-whatsapp-web-multidevice](https://github.com/aldinokemal/go-whatsapp-web-multidevice) | 5,134 | 2026-12-02 | WhatsApp REST API with webhooks, MCP and Chatwoot support |
| [chatwoot/chatwoot](https://github.com/chatwoot/chatwoot) | 40,913 | 2026-12-02 | Omni-channel support desk (Intercom alternative) |
| [enescingoz/awesome-n8n-templates](https://github.com/enescingoz/awesome-n8n-templates) | 26,669 | 2026-09-12 | 280+ ready workflows incl. WhatsApp |

Conclusion: channel plumbing is solved and free. A project whose novelty is "we connected WhatsApp" is dead on arrival.

### Ledger / accounting backends

[frappe/erpnext](https://github.com/frappe/erpnext) 41,800★ · [actualbudget/actual](https://github.com/actualbudget/actual) 30,604★ · [firefly-iii](https://github.com/firefly-iii/firefly-iii) 25,392★ · [aureuserp](https://github.com/aureuserp/aureuserp) 12,328★ · [akaunting](https://github.com/akaunting/akaunting) 10,358★ · [idurar-erp-crm](https://github.com/idurar/idurar-erp-crm) 8,979★ · [ever-gauzy](https://github.com/ever-co/ever-gauzy) 8,916★ · [beancount](https://github.com/beancount/beancount) 6,227★ — all actively pushed. Plus [sebastienrousseau/bankstatementparser](https://github.com/sebastienrousseau/bankstatementparser) 66★, which parses CAMT, PAIN.001, MT940, MT942, OFX/QFX, BAI2, CSV and PDF into unified transactions with 2-way reconciliation and beancount/hledger export — note the formats: all European/SWIFT, **no UPI and no Indian bank statement formats**; and [invoice2data](https://github.com/invoice2data/invoice2data) for PDF invoice extraction.

### Tally — already MCP-wrapped, including the safety pattern we would have invented

| Repo | Stars | Description (verbatim) |
|---|---|---|
| [ComplyEaze/bridge](https://github.com/ComplyEaze/bridge) | 36 | "open-source (Apache-2.0) TallyPrime MCP server for Claude Desktop, for CA firms and accountants. Reads the books on your own computer; prepares vouchers from bank statements as an import file. **Posting is off by default**; when on, you app[rove]…" |
| [vaijaaaaa/Tally-MCP-Server](https://github.com/vaijaaaaa/Tally-MCP-Server) | 3 | read ledgers/vouchers/P&L; create/update/delete masters; stdio, HTTP, .dxt |
| [rishiksaib/india-stack-mcp](https://github.com/rishiksaib/india-stack-mcp) | 2 | "MCP servers for Indian enterprise systems — Tally, Zoho Books, GST" |
| [dave8172/tally-aiagent](https://github.com/dave8172/tally-aiagent) | 2 | "Safe writes to Tally Prime for AI agents — refuses any name Tally does not already hold, and **reads every voucher back to prove what was stored**" |

That last one is worth staring at: "reads every voucher back to prove what was stored" is the proof-carrying instinct, already applied to Tally, in a 2-star repo.

### UPI / payment reconciliation — the near-identical prior art

| Repo | Stars | Description (verbatim, abridged) |
|---|---|---|
| [kakshilshah/khaata](https://github.com/kakshilshah/khaata) | 8 | "Self-hosted bookkeeping that reads your Indian bank statements — import CSVs, AI-categorize UPI/NEFT, reconcile monthly. MIT" |
| [adithyaathreya2264/payment-reconciliation-agent](https://github.com/adithyaathreya2264/payment-reconciliation-agent) | 7 | "matches bank, settlement, and invoice records **deterministically first, escalating to an LLM only for genuinely ambiguous cases**, with every decision and confidence score" |
| [Priyan120-dev/Wcc_ClearFlow](https://github.com/Priyan120-dev/Wcc_ClearFlow) | 3 | "automates invoice-to-UPI/bank payment reconciliation for small businesses in India. AI reads invoices, deterministic code matches payments, **a human approves every uncertain step**. Built for WCC Launchpad 30" |
| [mohit0patil1807-gif/SellSync](https://github.com/mohit0patil1807-gif/SellSync) | 2 | "WhatsApp chat-to-order parsing, single-source inventory, UPI payment reconciliation, dual fulfillment" |
| [shyampandey1104/erpnext-upi-soundbox-instant-reconciliation](https://github.com/shyampandey1104/erpnext-upi-soundbox-instant-reconciliation) | 1 | UPI **Soundbox audio** webhook → ERPNext POS auto-settlement |
| [COCO-WaterBird/AR_Reconciliation_agent](https://github.com/COCO-WaterBird/AR_Reconciliation_agent) | 0 | "deterministic matching, LLM-based exception analysis, human-in-the-loop review, audit-ready reporting" |
| [ilambit/devport-telegram-paybot](https://github.com/ilambit/devport-telegram-paybot) | 1 | Paytm/BharatPe payment verification with double-spend protection |

**This is the single most important finding for Track 1.** The architecture I had sketched (deterministic matching first → LLM only on ambiguity → confidence score → human approval → audit trail) is *word-for-word* what at least three public repos describe, one of them built for another hackathon. None of them has traction. So the space is **crowded with attempts and empty of products** — which means the failure mode is not "nobody thought of it", it is "everyone demos it and nobody survives the data".

### Indic speech and OCR (available, but thin and small)

[Bhashini-IITJ/IndicPhotoOCR](https://github.com/Bhashini-IITJ/IndicPhotoOCR) 57★ is the most substantive: a scene-text recognition toolkit across 11 Indian languages, from the Bhashini (Government of India language mission) group. Also [bhimrazy/receipt-ocr](https://github.com/bhimrazy/receipt-ocr) (receipt OCR engine), [parikshit-airex-lab/IndicASR-Bench](https://github.com/parikshit-airex-lab/IndicASR-Bench) (Whisper/MMS on Hindi, Marathi, Tamil, Kannada and Hinglish under babble noise, with Indic-aware WER/CER), [strikernd/whisper-lora-indic-asr](https://github.com/strikernd/whisper-lora-indic-asr) (LoRA Whisper, claims 0.34 WER). The ASR projects are 0–2★ experiments rather than tooling; IndicPhotoOCR is the exception in maturity.

Two implications: (a) Whisper-class models do Hindi/Marathi acceptably and LoRA fine-tunes are cheap; (b) **nothing off-the-shelf handles handwriting-in-Hindi invoices well** — that remains a real, hard, unclaimed problem. Note also that every ASR recipe in Superlinked's own cookbook uses `parakeet-tdt-0.6b-v3`, a 25-**European**-language model, so the organisers have no Indic speech precedent either.

## Commercial products (what we would be compared to)

| Product | What it does | Where it stops |
|---|---|---|
| Tally / Vyapar / Zoho Books / Busy | Full Indian SME accounting, GST billing, receivables reports | Require structured entry or bank feeds; no agent reads a shopkeeper's voice note |
| Khatabook / OkCredit | Digital ledger for kirana/small merchants, payment reminders over WhatsApp | Ledger + reminders, not reconciliation of arbitrary incoming evidence |
| Zamp, Nanonets, Docsumo, Doxis (ex-Klippa) | AI document processing for invoices/receipts, AP automation, sales-tax | Document-in → fields-out; assume clean PDFs and a finance team; no conversational capture, no Tally-round-trip with approval |
| Ramp, Brex | Corporate cards + receipt matching + AP | US/global card rails; not UPI, not GST invoices |
| Sarvam, Gnani | Indian-language speech models, voice agents for enterprise | Infrastructure/voice agents; they sell the speech layer, not the reconciliation |
| AiSensy, Interakt, Gupshup | WhatsApp Business API platforms, broadcast + chatbot | Message delivery and simple flows; not money matching |

None of these — verified by their own pages — closes the loop from "a photo of a handwritten chit, a 9-second Marathi voice note, and a UPI SMS" to "these three invoices are settled, this ₹4,200 short payment is a deduction, and here is the voucher for the accountant to approve". That is the cell.

## Track 1 verdict

- **Closest product worldwide:** for the *job*, Zamp / Nanonets / Docsumo (AP document AI) or Tally's own bank-reconciliation module; for the *interface*, Khatabook's WhatsApp ledger.
- **Most dangerous overlap:** the public hackathon repos above, plus Superlinked's own `personal/turn_messages_into_actions` recipe (multimodal input → typed actions → Python checks → human approval).
- **What is genuinely unclaimed:** rupee-exact allocation with **abstention**, on **mixed-tier evidence** (handwritten photo + voice + SMS + ledger), with an **audit trail a CA would accept**. Not the workflow — the *guarantee*.
- **Honest risk:** a judge who has seen a dozen Tally/UPI bots will ask what is different in one sentence. "Deterministic first, LLM for ambiguity, human approves" is not an acceptable answer, because three public repos say exactly that.

---

# Track 2 — Agentic Engineering

## Headline

The repair-agent space is mature and heavily capitalized (OpenHands 94.7k★, Aider 50.3k★, SWE-agent 20.9k★, plus Devin, Jules, Factory, CodeRabbit, Qodo, Greptile as products). The specific idea of proving a fix with an executable test is **not novel** — it is an established benchmark (SWT-Bench) and, as of **2026-12-01**, the subject of a paper that measures exactly the failure mode we wanted to expose. What nobody has shipped is a **product** that turns that discipline into a workflow with an honesty metric on real history. That is a narrower but real gap.

## The two papers that decide the question

### [SWT-Bench: Testing and Validating Real-World Bug-Fixes with Code Agents](https://arxiv.org/abs/2406.12952) — ETH Zurich, Mündler et al., v3 Feb 2025

> "we propose a novel benchmark based on popular GitHub repositories, containing real-world issues, ground-truth bug-fixes, and golden tests… Code Agents designed for code repair exceed the performance of systems designed specifically for test generation… it allows for a more fine-grained analysis using issue reproduction rate and coverage changes, providing a dual metric for analyzing systems designed for code repair. Finally, we find that **generated tests are an effective filter for proposed code fixes, doubling the precision of SWE-Agent**."

So: real-issue → reproduction-test benchmarking exists, with released data and code, and "tests as a filter that doubles precision" is a published, measured result. Any claim that our agent "proves fixes with tests" must be positioned as *application*, not invention.

### [Green CI, Swallowed Errors: LLM Agents Clear Warnings but Keep the Bug](https://arxiv.org/abs/2612.02421) — Chen, Mo, He; submitted **2026-12-01**

> "We ask whether a green build means the bug is fixed… agents rarely suppressed warnings on real bugs (at most 1.2%). On these traps, however, they cleared the warning and kept the bug in **22.5–75.0%** of cases… Plain CI accepted **85.8%** of these wrong repairs, and with the exception rules of ruff or pylint, 50.0%… Under the original CI, agents left the documented exception swallowed in **9.7–51.5%** of traps… **An executable contract witness in CI lowered it for 4 of the 5 agents tested.** On the half of the units with a witness, the rate fell from 12.6–54.8% to **0.0–6.0%**… **A passing build does not test the documented error path; pipelines should test it directly.**"

This is the strongest possible ammunition, and it is one day old: it *quantifies* "the model said it's fixed doesn't count", and it *demonstrates* that an executable witness collapses the failure rate. It also warns us: the paper's scope is narrow (exception-propagation traps, witness derived from a docstring), which is precisely the space left for a general product.

## Open source

### Repair / issue-to-PR agents

| Repo | Stars | Pushed | Notes |
|---|---|---|---|
| [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands) | 94,751 | 2026-12-02 | Full agent platform ("AI-Driven Development") |
| [Aider-AI/aider](https://github.com/Aider-AI/aider) | 50,339 | 2026-05-22 | Terminal pair programmer |
| [SWE-agent/SWE-agent](https://github.com/SWE-agent/SWE-agent) | 20,910 | 2026-11-23 | Issue → patch; also the code-repair task harness |
| [SWE-agent/mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) | 10,251 | 2026-11-23 | 100-line agent; README now steers development here |
| [SWE-bench/SWE-bench](https://github.com/SWE-bench/SWE-bench) | 6,282 | 2026-09-18 | The benchmark itself |
| [Kodezi/Chronos](https://github.com/Kodezi/Chronos) | 4,959 | 2025-11-12 | "debugging-first language model", claims SOTA on SWE-bench Lite |
| [qodo-ai/qodo-cover](https://github.com/qodo-ai/qodo-cover) | 5,693 | 2026-04-05 | Automated test generation to raise coverage |

`qodo-cover` matters: automated test generation is already a commercial product line, which means "we generate a test" alone is not a differentiator either.

### Migration / codemod (solved, deterministic, not agentic)

[ast-grep](https://github.com/ast-grep/ast-grep) 16,822★ · [jscodeshift](https://github.com/meta/jscodeshift) 10,050★ · [ts-migrate](https://github.com/airbnb/ts-migrate) 5,618★ · [gritql](https://github.com/biomejs/gritql) 4,632★ · [react-codemod](https://github.com/reactjs/react-codemod) 4,403★. Commercial: Moderne (deterministic layer between agents and code), AWS Transform, IBM Bob. The strongest migration products are deliberately **not** LLM-driven — a warning if we were tempted to "agentify" migrations.

### SRE / incident

[k8sgpt](https://github.com/k8sgpt-ai/k8sgpt) 8,365★ · [StackStorm](https://github.com/StackStorm/st2) 6,570★ · [rundeck](https://github.com/rundeck/rundeck) 6,388★ · [kagent](https://github.com/kagent-dev/kagent) 4,607★ · [HolmesGPT](https://github.com/HolmesGPT/holmesgpt) 4,039★ (CNCF Sandbox) · [Robusta](https://github.com/robusta-dev/robusta) (AI SRE, joining Freshworks) · [openstatus](https://github.com/openstatusHQ/openstatus) 9,294★. Crowded, and the credible ones lean on deterministic remediation plus a human gate. Also relevant: [coroot](https://github.com/coroot/coroot) 8,042★ root-cause analysis.

### Agent security / governance

[guardrails-ai/guardrails](https://github.com/guardrails-ai/guardrails) 7,658★ · [superagent](https://github.com/superagent-ai/superagent) 6,900★ · [microsoft/agent-governance-toolkit](https://github.com/microsoft/agent-governance-toolkit) 6,636★ (policy enforcement, zero-trust identity, execution sandboxing) · [NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector) 28,545★ (security scanner for agent skills) · plus the [lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) framing and [Defeating Prompt Injections by Design (CaMeL)](https://arxiv.org/abs/2503.18813). Governance-by-framework is a solved, well-funded category; inventing our own guardrail vocabulary would look naive.

## Commercial products

CodeRabbit, Qodo, Greptile, Graphite (PR review) · Devin, Jules, Factory, Copilot coding agent (issue→PR) · Trunk, BuildPulse, Datadog CI Visibility (flaky tests) · Codeflash (performance) · PagerDuty AIOps, incident.io, Rootly (incident). **None of their public pages claims to score the gap between what the agent said it fixed and what an executable proof confirms.** They claim review quality, speed, coverage — not honesty.

## Track 2 verdict

- **Does "proof-carrying fixes" already exist?** As a *research idea*, yes — SWT-Bench (2024) and Green CI (2026-12-01). As a *shipped workflow with a claimed-vs-verified metric on real repos*, no, I found none.
- **Most dangerous overlap:** Superlinked's own `agentic/route_coding_tasks_to_open_models_first` recipe, whose README states "A model that says 'done' is the least useful signal you have" and whose done-check is the test suite. A judge who knows the cookbook will recognise the skeleton.
- **What is genuinely unclaimed:** the **lie-rate** as the headline number — run N real reverted bug-fix commits, report *claimed* fixes vs *verified* fixes, and show that adding the witness changes what the agent is allowed to say. Plus generalization beyond exception traps (the Green CI paper's stated limit).
- **Honest risk:** "isn't this SWT-Bench / the routing recipe?" must be answered in the README's first four lines, not in a footnote.

---

# The gap map, in one table

| Cells | Occupied by |
|---|---|
| WhatsApp plumbing, ERP ledgers, Tally MCP, test generation, PR review, SRE triage, guardrail frameworks, codemods | Mature OSS + funded products — avoid |
| Deterministic-first + LLM-on-ambiguity + human approval for UPI reconciliation | ~7 public hackathon repos, 0–36★, none a product |
| Multimodal input → typed actions → human approval | Superlinked `personal/turn_messages_into_actions` recipe |
| Agent writes a reproduction test / tests decide done | SWT-Bench; cookbook routing recipe |
| "Green CI hides the bug", executable witness fixes it | Green CI paper (2026-12-01), research only |
| **Rupee-exact abstaining reconciliation over mixed-tier evidence, audited** | **nobody, at product quality** |
| **Claimed-vs-verified honesty metric on real repo history, shipped as a gate** | **nobody that I could find** |

# What I would tell the team

Both candidate ideas survive, but neither survives in the form I first pitched them, and the reason is different in each case:

- **Track 1** fails originality by *volume of attempts*, not absence of them. If we choose it, the only defensible thesis is a guarantee nobody else states (abstention + auditable allocation + ₹-exact on a labelled set), and we must name `Wcc_ClearFlow` and `payment-reconciliation-agent` in the README ourselves, before a judge does. It is also the more *demo-able* track for a non-technical judge, and the Indian-language handwriting gap is real.
- **Track 2** fails originality by *published research*, not by products. But it has something Track 1 lacks: a one-day-old paper that ends with a direct instruction — "pipelines should test it directly" — which our project can be the shipped answer to. That is the strongest available narrative: we are not claiming a new idea, we are implementing a measured recommendation that no product implements yet, on real history rather than synthetic traps.

Neither choice is safe. The decision should turn on which proof we can actually produce by Dec 7 with no SIE key yet and no Docker: a ₹-exact reconciliation over ~60 labelled payments is achievable on this machine; a reverted-bug corpus plus witness verification across N real repos is also achievable, because both run purely on local git history and SIE calls.

# Sources

GitHub REST API via `tools/gh.js` (responses cached in `.research-cache/`), captured 2026-12-02. Papers: <https://arxiv.org/abs/2406.12952>, <https://arxiv.org/abs/2612.02421>, <https://arxiv.org/abs/2503.18813>. Organiser sources: <https://github.com/superlinked/cookbook>, <https://superlinked.com/guardrails>. Vendor pages read for Zamp, Nanonets, Docsumo, Doxis/Klippa, Sarvam, Gnani, Vyapar, Tally, Zoho Books, Ramp, AiSensy, CodeRabbit, Qodo, Greptile, Trunk, BuildPulse, Moderne, AWS Transform, Devin, Jules, Factory.
