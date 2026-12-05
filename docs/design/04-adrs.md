# 04 - Architecture Decision Records (ADRs)

**Document ID:** EP-ADR-004
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Tech Lead
**Reviewers:** Project Lead
**Version date:** 2026-12-05

An ADR records a decision that is expensive to reverse. Format: context, options, decision, consequences, follow-ups.

---

## ADR-0001 - Build a code-fixing agent, not a privacy auditor

**Status:** Accepted
**Date:** 2026-12-05

### Context
A deletion auditor produces a report. Track 2 rewards an agent that performs engineering work end to end and proves it. The same technical machinery can be framed either way, but the framing decides whether judges see engineering or compliance.

### Options
1. **Auditor:** scan stores, report survivors, recommend fixes.
2. **Code-fixing agent:** trace survivors to code, patch, test, prove, open a PR.
3. **Hybrid:** audit first, patch only with approval.

### Decision
Option 2, with a human approval gate before patches on a shared branch.

### Consequences
- The artifact is a diff, a test suite, and a PR - not a PDF.
- The agent must root-cause in code, which raises autonomy and difficulty.
- Track fit improves: it is now "fix a class of bugs across a repo, with tests."
- Scope grows; the cut order must protect the repair loop.

### Follow-ups
- Keep the word "audit" out of the README headline.
- Demo the PR/diff as the primary artifact.

---

## ADR-0002 - Split Investigator and Synthesizer

**Status:** Accepted
**Date:** 2026-12-05

### Context
A single structured-output agent tends to emit the schema immediately and skip tools, sometimes inventing evidence. Superlinked's `contract-review-agent` demonstrates the fix: separate "gather with tools" from "format the result."

### Options
1. One agent with tools and a typed output.
2. Investigator (tools, no structured output) + Synthesizer (structured, no tools).
3. Three agents: planner, investigator, synthesizer.

### Decision
Option 2, with a lightweight Planner that chooses the next store and hypothesis.

### Consequences
- The Investigator cannot short-circuit to a hallucinated answer.
- The Synthesizer can only format evidence it receives.
- More calls and more orchestration code; worth it for grounded output.

### Follow-ups
- Log the evidence bundle passed between the two agents.
- Test that the Investigator calls every required tool at least once.

---

## ADR-0003 - Use local mock stores, not live cloud systems

**Status:** Accepted
**Date:** 2026-12-05

### Context
The brief explicitly allows mock APIs and synthetic data. Live cloud connectors would consume the build window and introduce credentials, cost, and irreversibility.

### Options
1. Live cloud (S3, Postgres, log SaaS, email API).
2. Local mocks (SQLite, JSON log, cache dir, CSV, email outbox, backup zip).
3. Hybrid: local mocks with one real connector.

### Decision
Option 2 for the hackathon; the adapter interface keeps Option 1 open.

### Consequences
- Six stores are reproducible and safe.
- The "any app" claim rests on the adapter interface and the surprise-store demo, not on a real cloud integration.
- Reviewers may ask for a real connector; the interface is the answer.

### Follow-ups
- Ship one adapter template in the repo.
- Demonstrate a new store at demo time.

---

## ADR-0004 - Seven SIE roles across four SIE primitives, with an ablation

**Status:** Accepted
**Date:** 2026-12-05

### Context
The brief asks for meaningful SIE use, not a single embeddings call. The system needs extraction, matching, ranking, classification, safety, and vision.

### Options
1. Embeddings only.
2. Embeddings + rerank.
3. Full specialist set with an ablation.

### Decision
Option 3: GLiNER2 (extract), BAAI/bge-m3 dense + sparse (encode), Qwen3-Reranker (score), GLiClass (classify), Qwen3Guard (guard), PaddleOCR-VL (OCR). Run the same cases with SIE on and off.

### Consequences
- Every capability has a named job and a measurable contribution.
- More cold starts and more cost; mitigate with caching and model pinning.
- The ablation becomes the required measured number.

### Follow-ups
- Publish recall and survivors for both modes.
- If a role does not move a metric, say so.

---

## ADR-0005 - Four independent safety mechanisms

**Status:** Accepted
**Date:** 2026-12-05

### Context
The brief requires an allowlist, human approval, blocked destructive actions, and an audit log. A single "are you sure?" prompt is not a safety model.

### Options
1. Prompt-level instruction.
2. One approval gate.
3. Layered controls: allowlist, approval, destructive block, kill switch, guard, audit.

### Decision
Option 3.

### Consequences
- More code and more demo steps; each control is independently testable.
- A blocked action becomes a demo requirement, not an afterthought.
- The kill switch must be demonstrated.

### Follow-ups
- Test each control with a hostile input.
- Record the blocked action in the receipt.

---

## ADR-0006 - Typed receipt plus a verified-run bundle

**Status:** Accepted
**Date:** 2026-12-05

### Context
"The model said it's fixed" is explicitly not proof. The project needs evidence a judge can re-derive offline.

### Options
1. Console output only.
2. A JSON report.
3. A typed receipt + manifest + ledger + `score.py` + `uv run ep verify`.

### Decision
Option 3, following Superlinked's example structure.

### Consequences
- Every published number is checkable.
- The run must be deterministic enough to re-derive; normalization is mandatory.
- More artifacts to maintain, but they are the product's credibility.

### Follow-ups
- Freeze the receipt schema in [`12-interface-spec.md`](12-interface-spec.md).
- Make the verify command the last step of every run.

---

## ADR-0007 - Python 3.12, uv, SQLite, no Docker

**Status:** Accepted
**Date:** 2026-12-05

### Context
The build machine is Windows native with no Docker, no WSL, no `pg_config`, and a Python alias stub. `uv` provisions Python 3.12 inside the workspace.

### Options
1. Install Docker Desktop + WSL.
2. Use Python 3.12 + `uv` + SQLite locally.
3. Use Node for everything.

### Decision
Option 2.

### Consequences
- The demo runs anywhere Python runs.
- No container isolation; the allowlist and kill switch carry more weight.
- The SIE client and Playwright are available through existing tooling.

### Follow-ups
- Pin interpreter and dependencies.
- Document the Windows-specific environment variables in the runbook.

---

## ADR-0008 - Four P0 stores, two P1 stores

**Status:** Accepted
**Date:** 2026-12-05

### Context
Six stores make a compelling story but exceed a safe build window. The demo must protect the core loop.

### Options
1. Six stores from day one.
2. Four P0 (DB, log, CSV, email) + two P1 (cache, backup).
3. Two stores only.

### Decision
Option 2.

### Consequences
- The core proof (4 → 0) is achievable.
- Cache and backup are stretch; OCR is P1.
- The cut order is explicit and does not touch Alice.

### Follow-ups
- Adapters for P1 are scaffolded but not required for the headline number.
