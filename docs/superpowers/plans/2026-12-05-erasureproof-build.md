# ErasureProof Build Implementation Plan

> **For agentic workers:** executed natively in one session, phase by phase. Each phase ends with a runnable checkpoint.

**Goal:** A Track 2 agent that runs a real deletion request against a live django-oscar shop, finds every store where the customer survives, traces survivors to the Oscar code that wrote them, patches that code with a regression test, remediates existing copies under approval, verifies by rescan and tests, and issues a typed receipt that `ep verify` re-derives offline.

**Architecture:** Python package `erasureproof` (src layout). A deterministic orchestrator drives LLM roles (planner, investigator, surgeon) through one MCP tool registry that enforces policy and writes a hash-chained audit log. SIE does PII extraction, identity matching, code retrieval, reranking, store classification and guarding. Verification is code, never model opinion.

**Tech Stack:** Python 3.12, Django 6.1 + django-oscar 4.2.2 (pinned `9d1f73c`), sie-sdk 0.11.5, mcp, pydantic 2, typer, httpx, requests, pytest.

**Spec:** `docs/ERASUREPROOF.md`, amended by the review in chat on 2026-12-05 (see Global Constraints).

## Global Constraints

- SIE models must be ones `GET /v1/models` lists on Serverless (verified 2026-12-05): `superlinked/pii-redact`, `BAAI/bge-m3` (+`:sparse`), `Qwen/Qwen3-Reranker-0.6B`, `knowledgator/gliclass-instruct-large-v1.0`, `fastino/gliguard-LLMGuardrails-300M`, `Qwen/Qwen3Guard-Gen-4B`, `deepseek-ai/DeepSeek-V4.1-Flash-1017`.
- Frontier LLM: numes `deepseek/deepseek-v4.1-flash:free`, falling back to SIE-served DeepSeek V4.1 Flash. Model ids live in `config.yaml` only.
- Alice is a registered customer, not a guest. The deletion path is Oscar's own `ProfileDeleteView` over HTTP.
- Orders are financial records: PII on them is anonymised, the order row is kept. Carol's order is under a litigation hold and is kept intact.
- Two kinds of repair, named separately: code repair (patch + regression test that fails before and passes after) and data remediation (existing copies, approved, audited).
- No raw PII in ledger, audit, receipt or committed artifacts: hashes and locations only.
- Agents never touch stores or files directly: every action goes through the tool registry.
- Numbers in README come from `score.py`; `ep verify` runs offline.
- Never open a PR against upstream django-oscar; only against the operator's fork.

## Review Focus

- A store that cannot be read is `not_verified`, never `clean`.
- Another user's data (Dave, the other Bob) is never removed: control-user fingerprints must be unchanged.
- An LLM patch that does not apply, breaks Oscar tests, or edits outside the allowlist is rejected and reverted.
- SIE outage or cold start: retries honour `Retry-After`; a failed guard call blocks (fail closed).
- Re-running a completed request is a no-op reporting `already_absent`.

## Phases

| Phase | Deliverable | Checkpoint |
|---|---|---|
| 1 | Package, config, target app overlay, seed, live HTTP world traffic, store adapters, baseline scan | `ep world` then `ep scan alice --arm baseline` lists hits in 4 P0 stores after the app's delete |
| 2 | SIE client (ledger, cache, cassettes), SIE detector, identity resolution, guard | `ep scan alice --arm sie` finds prose name/address/obfuscated email |
| 3 | Policy (allowlist, destructive, approval, kill switch, holds), audit chain, tool registry, MCP server | `ep mcp list`; denied unscoped DELETE in audit |
| 4 | LLM client, planner, investigator, surgeon, verifier, orchestrator, Oscar worktree | Alice 4 → 0 with patches + tests green |
| 5 | Bob (ask, then confirmed), Carol (guard + hold), receipt, PR to fork | three cases in one run |
| 6 | Gold set, ablation, score, verify, report | `compare.json`; `ep verify` PASS offline; tamper fails |
| 7 | Own test suite, README and docs rewrite, independent review | `pytest` green; review findings fixed |
