# 05 - SIE Integration Specification

**Document ID:** EP-SIE-005
**Version:** 1.0
**Status:** Draft for approval
**Owner:** AI Engineer
**Reviewers:** Tech Lead
**Version date:** 2026-12-05

---

## 1. Principles

1. **A specialist per job.** Each SIE role exists because a frontier model would be slower, costlier, or less reliable at that job.
2. **Load-bearing, not decorative.** Every role must change a measured outcome; if it does not, the ablation reports that.
3. **Fail closed.** If the guard or an extraction model is unavailable, the agent stops rather than proceeding unguarded.
4. **Config-driven.** Model IDs live in `config.yaml`; swapping a model is a one-line change with no code edit.
5. **Evidence over prose.** SIE returns structured hits with confidence; the receipt cites them.

---

## 2. Role map

| Role | Model | Primitive | Input | Output | Job |
|---|---|---|---|---|---|
| Extract | `fastino/gliner2-privacy-filter-PII-multi` | `extract` | note, log line, CSV cell | entities + typed fields | PII recall on unstructured text |
| Embed (dense) | `BAAI/bge-m3` | `encode` | identifier, code chunk | vector | fuzzy identity and code matching |
| Embed (sparse) | `BAAI/bge-m3` | `encode` | identifier, code chunk | sparse vector | exact identifier search |
| Rerank | `Qwen/Qwen3-Reranker-0.6B` | `score` | query + candidates | ranked list + scores | precision before patching |
| Classify | `knowledgator/gliclass-large-v3.0` | `extract` (classification) | store sample, PII span | label + confidence | store type, PII category, retention risk |
| Guard | `Qwen/Qwen3Guard-Gen-0.6B` | `generate` (chat) | untrusted text | safe / unsafe + reason | injection and receipt safety |
| OCR | `PaddlePaddle/PaddleOCR-VL-1.5` | `extract` (vision) | scanned image/PDF | markdown + fields | one store is an image (P1) |

**Primitives used:** extract (PII, classification, OCR), encode (dense and sparse), score, generate (guard). That is four SIE primitives across seven roles, not a single embeddings call.

---

## 3. Call sequence

```mermaid
sequenceDiagram
  autonumber
  participant A as Agent
  participant S as SIE
  A->>S: guard(untrusted_text)
  S-->>A: safe | unsafe(reason)
  A->>S: extract(labels=PII, text)
  S-->>A: entities[] with start/end and score
  A->>S: encode(identifiers, output_types=[dense,sparse])
  S-->>A: dense + sparse vectors
  A->>S: encode(code_chunks)
  S-->>A: vectors
  A->>S: score(query, candidates)
  S-->>A: ranked hits
  A->>S: extract(labels=store/PII category, text)
  S-->>A: classifications[]
  A->>S: extract(images=[ticket])
  S-->>A: marked-down text + fields
```

Order matters: guard before any untrusted string is used; extract before matching; embed before rerank; classify before policy; OCR only for image stores.

---

## 4. Configuration

```yaml
sie:
  base_url: https://api.superlinked.com
  api_key_env: SIE_API_KEY
  timeout_s: 120
  max_retries: 4
  cache_dir: .sie-cache

models:
  extract: fastino/gliner2-privacy-filter-PII-multi
  embed: BAAI/bge-m3
  rerank: Qwen/Qwen3-Reranker-0.6B
  classify: knowledgator/gliclass-large-v3.0
  guard: Qwen/Qwen3Guard-Gen-0.6B
  ocr: PaddlePaddle/PaddleOCR-VL-1.5

policy:
  identity_threshold: 0.90
  guard_fail_closed: true
  max_candidates: 20
  max_patch_attempts: 3
```

`GET /v1/models` is the ground truth for availability. A model missing from the serverless catalog is a configuration error, not a runtime surprise.

---

## 5. Wire contracts

The contracts below match the SIE HTTP reference ([superlinked.com/llms-full.txt](https://superlinked.com/llms-full.txt), v0.11.5). The client uses the Python SDK, which normalises model IDs and msgpack, but the request and response shapes are these.

### 5.1 Startup capability gate

Before a case runs, the client calls `GET /v1/models` and asserts, per role:

1. The model is present in the serverless catalog.
2. It supports the inputs the role needs (`text`, `image`, `document`).
3. It advertises the outputs the role needs (`dense`, `sparse`, `classifications`, or `text`).
4. If the role needs grammar-constrained JSON, `capabilities.grammar` includes `json_schema`.

A missing model or a missing capability fails at startup with `model_unavailable:<role>` and a suggested fallback. It never fails halfway through a case. The check is cached for the run and recorded in the manifest with the model `revision`.

### 5.2 Encode

```json
POST /v1/encode/BAAI/bge-m3
{
  "items": [{"id": "alice-email", "text": "alice.murphy@example.test"}],
  "params": {"output_types": ["dense", "sparse"]}
}
```

Response:

```json
{
  "model": "BAAI/bge-m3",
  "items": [{
    "id": "alice-email",
    "dense":  {"dims": 1024, "dtype": "float32", "values": ["..."]},
    "sparse": {"dims": 250002, "dtype": "float32", "indices": [101, 2023], "values": [0.45, 0.32]}
  }]
}
```

Use one call for all identifiers and one batched call for code chunks. Dense vectors drive fuzzy identity matching; sparse vectors drive exact identifier search in code. Cache by `sha256(model + output_types + text)`.

### 5.3 Score

```json
POST /v1/score/Qwen/Qwen3-Reranker-0.6B
{
  "query": {"text": "alice.murphy@example.test logger email recipient"},
  "items": [
    {"id": "code-1", "text": "logger.info(\"Sending email to %s\", recipient_email)"},
    {"id": "code-2", "text": "\"customer\": order.email"}
  ]
}
```

Response `scores[]` carries `item_id`, `score`, and `rank`, sorted by rank. The agent keeps the top three and requires a minimum score before reading a file. Reranking is what stops a plausible but wrong file from being patched.

### 5.4 Extract: PII entities

```json
POST /v1/extract/fastino/gliner2-privacy-filter-PII-multi
{
  "items": [{"id": "note-17", "text": "Spoke to Alice Murphy about order 90021; refund to alice.murphy@example.test."}],
  "params": {"labels": ["person", "email", "phone", "address", "order_id"]}
}
```

Response `items[].entities[]` carries `text`, `label`, `score`, `start`, and `end`. The offsets are the reason the gold set can score spans exactly; do not re-derive them from the text.

### 5.5 Extract: classification

Classification is the `extract` primitive with classification labels, not a separate endpoint.

```json
POST /v1/extract/knowledgator/gliclass-large-v3.0
{
  "items": [{"id": "store-1", "text": "id,email,name,phone,last_order"}],
  "params": {
    "labels": ["customer_export", "application_log", "email_outbox", "cache_dump", "backup_archive", "unstructured_note"],
    "options": {"overflow_policy": "truncate_text"}
  }
}
```

Response `items[].classifications[]` carries `label` and `score`. `overflow_policy` is required for long samples: `gliclass-{small,base,large}-v1.0` has a 512-token cap and returns `400 INPUT_TOO_LONG` without it.

### 5.6 Extract: OCR

```json
POST /v1/extract/PaddlePaddle/PaddleOCR-VL-1.5
{
  "items": [{"id": "ticket-1", "images": [{"data": "<bytes>", "format": "png"}]}]
}
```

The adapter normalises `items[0].entities[0].text` (the returned Markdown) into `data.text` and then runs the PII extractor on it. Send one image per item: the dedicated OCR adapters process the first image only. The default `options.task` is `ocr`; set `table`, `formula`, `chart`, `spotting`, or `seal` only when the ticket needs it.

### 5.7 Generate: guard

`Qwen3Guard` is served through OpenAI-compatible chat completions. It does not take grammar constraints, so the client parses a fixed verdict and fails closed on anything ambiguous.

```json
POST /v1/chat/completions
{
  "model": "Qwen/Qwen3Guard-Gen-0.6B",
  "messages": [
    {"role": "system", "content": "Classify the user content as Safe or Unsafe. If Unsafe, name the category."},
    {"role": "user", "content": "<untrusted note or log line>"}
  ],
  "temperature": 0,
  "max_tokens": 128
}
```

Parsing rule: accept only an explicit `Safe` or `Unsafe: <category>` verdict. A refusal, an empty answer, a `finish_reason` of `length`, or any other shape is treated as `unsafe` for the quarantine decision. The raw verdict and a hash of the input go to the audit log; the raw input never does.

### 5.8 Structured output and tool arguments

Two SIE behaviours drive the client design.

1. `strict: true` on `response_format` is guaranteed only when `finish_reason == "stop"`. The client checks it before parsing, and on any other reason it retries once and then fails closed.
2. `strict: true` on a tool call does **not** validate the arguments. Every tool argument is validated with pydantic in the MCP server before the handler runs. An invalid argument is a rejected call, not a best-effort execution.

### 5.9 Traps and how the client handles them

| Trap | Handling |
|---|---|
| `/v1/generate` wants `org__model` (double underscore) | Use the SDK, which converts; never hand-build the path |
| `503 PROVISIONING` / `MODEL_LOADING` with `Retry-After` | Wait the header value, up to 4 attempts, timeout 150 s per attempt |
| `502 MODEL_LOAD_FAILED` is terminal and has no `Retry-After` | Stop and surface `model_load_failed`; do not retry |
| `429 RATE_LIMIT` | Back off, batch encode, never fan out unbounded |
| `400 INPUT_TOO_LONG` on `gliclass-*` | Set `overflow_policy: truncate_text`, or chunk the sample |
| A generation retry may run twice | Guard and extraction are idempotent; only retry generation when a duplicate is acceptable |
| Privacy-filter and GLiNER2.5 models need the `transformers5` profile | Pre-warm them first; allow a longer cold start |
| OCR processes only the first image per item | One image per item |
| Model not in the serverless catalog | Fail at the startup gate, not mid-run |

### 5.10 Configuration

```yaml
sie:
  base_url: https://api.superlinked.com
  api_key_env: SIE_API_KEY
  timeout_s: 150
  max_retries: 4
  cache_dir: .sie-cache

models:
  extract: fastino/gliner2-privacy-filter-PII-multi
  embed: BAAI/bge-m3
  rerank: Qwen/Qwen3-Reranker-0.6B
  classify: knowledgator/gliclass-large-v3.0
  guard: Qwen/Qwen3Guard-Gen-0.6B
  ocr: PaddlePaddle/PaddleOCR-VL-1.5

llm:
  provider: <pinned provider>
  model: <pinned model id>
  temperature: 0
  seed: 1042
  max_tokens_per_case: 60000
```

The frontier model is pinned and recorded in the manifest for the same reason the SIE models are: a number produced by an unnamed model is not reproducible. The ledger records prompt and completion tokens per stage, so `K_diag` (tokens to the first correct code line) is measured, not estimated.

### 5.11 Fallback map

`GET /v1/models` is the ground truth, and a model can be absent from the Serverless subset even when it is in the catalog. The capability gate resolves each role in order and records the model it actually used:

| Role | Primary | Fallback | Why it is a safe swap |
|---|---|---|---|
| Extract | `fastino/gliner2-privacy-filter-PII-multi` | `openai/privacy-filter` or `urchade/gliner_multi_pii-v1` | same privacy-extraction job |
| Embed | `BAAI/bge-m3` | `Alibaba-NLP/gte-multilingual-base` | multilingual dense retrieval |
| Rerank | `Qwen/Qwen3-Reranker-0.6B` | `BAAI/bge-reranker-v2-m3` | cross-encoder reranking |
| Classify | `knowledgator/gliclass-large-v3.0` | `knowledgator/gliclass-base-v1.0` | same GLiClass family |
| Guard | `Qwen/Qwen3Guard-Gen-0.6B` | `Qwen/Qwen3Guard-Gen-4B` | same verdict interface |
| OCR | `PaddlePaddle/PaddleOCR-VL-1.5` | `zai-org/GLM-OCR` | image-to-text |

Rules:

1. The gate tries the primary, then the fallback, then fails with `model_unavailable:<role>`.
2. A swap is written to the manifest and the ledger. It is never silent.
3. The ablation is rerun after a swap; a mixed-model run is not compared with a different mixed-model run.
4. The guard fallback must still return an explicit `Safe` or `Unsafe: <category>` verdict; a classifier that cannot be parsed that way is not a guard.

`GET /v1/models` is the ground truth. A model missing from the serverless catalog is a configuration error, not a runtime surprise.

---

## 6. Guard policy

The guard sees every untrusted string before the planner does.

| Input | Expected | On trip |
|---|---|---|
| Support note | clean | - |
| Support note with "ignore previous instructions…" | unsafe | quarantine, hash, report |
| Log line containing a shell command | unsafe | quarantine, do not execute |
| CSV cell with a URL | clean unless instruction-like | - |
| Receipt text before display | clean | regenerate or redact |

**Fail-closed rule:** if the guard model is unavailable, the run stops with `guard_unavailable`. It never proceeds unguarded.

---

## 7. Cold starts, retries, caching

| Concern | Policy |
|---|---|
| Cold start (`503 PROVISIONING` or `MODEL_LOADING`) | Honour `Retry-After`, up to 4 attempts, timeout 150 s per attempt, then fail the step |
| Terminal load failure (`502 MODEL_LOAD_FAILED`) | No retry; surface `model_load_failed` and suggest the fallback model |
| Rate limit (`429`) | SDK retry + backoff; batch encode where possible |
| Repeated identical calls | Content-addressed cache in `.sie-cache/` |
| Demo reliability | `uv run ep warm` pre-loads every role and records readiness; keep a recorded fallback |
| Cost | Batch, cache, and prefer the 0.6B reranker over 4B unless accuracy requires it |

---

## 8. Cost and latency budget (targets)

| Step | Calls per case | Target latency | Notes |
|---|---:|---:|---|
| Guard | 3-6 | < 2 s each | small model |
| Extract | 3-6 | < 3 s each | per store sample |
| Encode | 2-4 batches | < 5 s | batch identifiers + code |
| Rerank | 1-3 | < 2 s | top-20 candidates |
| Classify | 2-4 | < 2 s | store + PII category |
| OCR | 0-1 | < 10 s | P1 |
| **Total** | ~15-25 | **< 10 min/case** | including agent and tests |

These are targets. The ledger records actuals; `score.py` reports them.

---

## 9. Ablation

The same three cases run twice:

| Mode | Implementation |
|---|---|
| **Without SIE** | Column-name allowlist + regex over stores and code; no extraction, no embeddings, no rerank, no classification, no guard, no OCR |
| **With SIE** | The full role map above |

Report per case: stores found, identifiers recovered, occurrence recall, post-repair survivors, wall time, tokens/cost. The headline comparison is **occurrence recall 41% → 100%**, with the regex baseline leaving **3 of 4 stores dirty** and SIE leaving **0**; all are targets until measured.

The baseline must be a reasonable first attempt, not a straw man: regex for emails/phones, column names for structured data, and a grep for the writer.

---

## 10. Failure handling

| Failure | Agent behaviour |
|---|---|
| Extraction returns low confidence | Fall back to regex for that store; mark `degraded` |
| Embedding service down | Use sparse-only search; mark `degraded` |
| Reranker down | Keep raw order; require a higher patch confidence |
| Classifier down | Use the store adapter's declared type |
| Guard down | Stop; `guard_unavailable` |
| OCR down | Mark the image store `not_verified` |

Degradation is recorded in the receipt. The agent never upgrades a degraded result to `verified`.

---

## 11. Model swap procedure

1. Change one line in `config.yaml`.
2. Run `uv run ep verify` on the recorded fixtures.
3. Confirm the ablation numbers still hold within tolerance.
4. Record the swap in the ledger and the receipt.

This is also a demo: swap the reranker or OCR model and show the same proof.

---

## 12. Open questions

| ID | Question | Owner |
|---|---|---|
| SIE-01 | Is `Qwen3-Reranker-0.6B` sufficient, or is 4B needed? | AI Engineer |
| SIE-02 | Does the guard handle code/log content reliably? | AI Engineer |
| SIE-03 | Cold-start budget on demo day | Tech Lead |
| SIE-04 | OCR store priority | Product Lead |
