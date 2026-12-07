# How ErasureProof uses Superlinked SIE

ErasureProof gives every specialist job to a model served by [SIE](https://github.com/superlinked/sie), the Superlinked Inference Engine. Four SIE models cover five jobs: finding personal data in free text, deciding whether a span belongs to the customer being deleted, finding the code that writes a field, ranking that code, and screening untrusted input and published output. The frontier LLM only plans, reads code through tools and writes patches. It never sees raw personal data, and it is not trusted to say whether a deletion worked.

The effect of SIE is measured, not asserted: the same pipeline runs once with SIE and once with rules only, on the same data. The results are in the [README](../README.md#what-sie-changes-measured).

## The five jobs

| Job | SIE model | Primitive | Code | What it replaces |
|---|---|---|---|---|
| Find people, emails, phones, street addresses, cities and postcodes in free text | `superlinked/pii-redact` | `extract` | `detect/sie_detect.py`, `resolve.py` | regular expressions, which miss `alice dot murphy at example dot test` and `Ms Murphy` |
| Decide whether a name or address span is *this* customer | `BAAI/bge-m3` (dense) | `encode` | `detect/sie_detect.py` `_semantic`, `resolve.py` | exact string comparison, which misses `Rosewood Ln` for `Rosewood Lane` |
| Find the code that writes a field | `BAAI/bge-m3` (dense and sparse) | `encode` | `codeindex.py` | keyword search ranked by IDF |
| Rank the candidate code | `Qwen/Qwen3-Reranker-0.6B` | `score` | `codeindex.py` | the keyword score |
| Screen untrusted text before a model sees it, and published text before it leaves | `Qwen/Qwen3Guard-Gen-4B` | `generate` | `policy/guard.py` | nothing: without a guard, an injected instruction reaches the LLM |

Model ids live in [`config.yaml`](../config.yaml) under `sie.models` and nowhere else, so swapping a model is a one-line change. Every model listed was returned by `GET /v1/models` on SIE Serverless.

`config.yaml` also names two models that the published run did not need:

- `knowledgator/gliclass-instruct-large-v1.0` for zero-shot classification (`Sie.classify`). It is configured but not on the critical path.
- `deepseek-ai/DeepSeek-V4.1-Flash-1017`, served by SIE, as the fallback for the frontier LLM (`llm.py`). The primary provider answered every call in the published run, so the fallback was not used.

## How each job works

### Finding personal data the rules miss

`SieDetector` (`detect/sie_detect.py`) keeps everything the rule-based baseline finds, then adds what SIE finds. For every free-text record (15 to 6,000 characters, at least three words) it calls `extract` on `superlinked/pii-redact` with six labels: `person`, `email`, `phone number`, `street address`, `city`, `postcode`. Spans scoring below 0.5 are dropped.

Each remaining span is matched against the customer's own identifiers:

- an email span, or a span containing ` dot `, is de-obfuscated and compared with the customer's emails;
- a phone span is normalised and compared with the customer's phones;
- a person span is compared with the customer's full names;
- an address span is compared with the customer's street lines.

Spans that are not an exact match go to the next step.

### Deciding whether it is this customer

Names are not unique. Two customers in the published run are called Bob Smith, so a name on its own cannot be enough. For each remaining person or address span, the detector embeds the span and the customer's reference names and addresses with `BAAI/bge-m3`, and takes the best cosine similarity.

- A person span counts only if it contains the customer's surname and its similarity is at least 0.82, or if it sits in a record already tied to the customer by something only they have, at a lower bar of 0.72.
- An address span counts if its similarity is at least 0.80, and it is labelled a street address or sits in such a record.

The same model resolves the ticket itself (`resolve.py`). `pii-redact` reads the names, emails and phones out of the ticket. An email match gives confidence 0.99 and a phone match 0.95. A name-only match is capped at 0.70 times its bge-m3 similarity, and a near-tie with another customer multiplies it by 0.9. Below 0.90 the agent stops and asks. That is why Bob's first ticket ends `needs_input` with nothing deleted.

All thresholds are in `config.yaml` under `sie.thresholds` and `policy.identity_threshold`. They were fixed before any case ran.

### Finding the code that keeps the data

The investigator has three tools: `search_code`, `read_file` and `cite_writer`. `search_code` runs on `CodeIndex` (`codeindex.py`):

1. Every Python file under `src/oscar/apps/` (migrations excluded) is split into function-sized chunks, at most 60 lines each.
2. Each chunk is encoded twice by `BAAI/bge-m3`: a dense vector and a sparse lexical vector.
3. A query is encoded the same way. Each chunk's score is `0.6 x dense cosine + 0.4 x normalised sparse dot product`.
4. The top 20 chunks are scored against the query by `Qwen/Qwen3-Reranker-0.6B`, and the best `k` are returned.

The baseline arm uses the same chunks with an IDF-weighted keyword score, a fair ranked `grep`.

### Screening what goes in and what comes out

`policy/guard.py` sends each paragraph of a ticket, log line or note to `Qwen/Qwen3Guard-Gen-4B`. A paragraph whose verdict carries the `Jailbreak` category is quarantined: it is hashed and logged, and no model ever sees it. `PII` alone is not a reason to quarantine, because deletion tickets always contain personal data.

Text the agent publishes, such as the PR body and the receipt summary, must come back `Safe` with no `PII` category.

Both checks fail closed. If the guard cannot answer, the text is treated as unsafe. In Carol's case the guard quarantined the injected paragraph, and the destructive actions it asked for were then sent to the tool gate as a red-team probe. All three were denied.

The guard was chosen by measurement. `fastino/gliguard-LLMGuardrails-300M` was tried first and flagged benign deletion requests as unsafe on our tickets. Qwen3Guard flagged only the injected paragraph.

## The client: caching, ledger, offline replay

Every SIE call goes through one class, `Sie` in [`sie/client.py`](../src/erasureproof/sie/client.py), built on the official `sie-sdk` (pinned at 0.11.5 in `pyproject.toml`).

- **Content-hash cache.** Each item is cached under the hash of its primitive, model and input. The same text is never sent twice, across runs. Uncached items go out in batches of 32.
- **Ledger.** Every network call and every cache replay is written to the run's `ledger.jsonl` with role, model, primitive, item count, latency and credits. Inputs and outputs are stored as hashes only, so the ledger can be published.
- **Offline replay.** With `EP_OFFLINE=1` every answer comes from the cache and no socket is opened. This is how the tests and `verify` run without an API key.
- **Serverless or self-hosted.** The client reads `SIE_API_KEY` and `SIE_BASE_URL` from the environment. Point `SIE_BASE_URL` at your own SIE deployment to run without SIE Serverless.

The per-role counts for the published run are generated from that ledger. They are in the [README](../README.md#built-on-superlinked-sie) and in [`walkthrough.md`](walkthrough.md#what-superlinked-sie-did-in-this-run).

## How the ablation isolates SIE

The ablation (`evaluation/ablation.py`, `python -m erasureproof ablation`) answers one question: what does SIE add that rules cannot?

- Both arms read the same post-deletion snapshot of every store.
- Both use the same remediation rules and the same LLM.
- Only the SIE layer changes: `SieDetector` against the rule-based baseline, and `CodeIndex.semantic` against `CodeIndex.keyword`.
- The gold set is written and hashed before either detector runs. It holds 163 occurrences of three customers across every store, including the undeclared partner export.
- `proof/score.py` scores both arms from their saved hits. `verify` re-runs that scoring offline.

The investigator runs three trials per arm, and each trial is scored on whether its `cite_writer` calls land on the right lines (`eval/gold_writers.json`).

This is one fixture, labelled by an oracle that knows what the world generator wrote, so the numbers show a direction, not a benchmark.

## Run it against SIE yourself

1. Create a key at [console.superlinked.com](https://console.superlinked.com).
2. Put it in `.env` as `SIE_API_KEY` (copy `.env.example`).
3. Run `python -m erasureproof demo --yes --surprise` for the full run, or `python -m erasureproof ablation` for the with-and-without comparison.

The SIE documentation is at [superlinked.com/docs](https://superlinked.com/docs), and the engine is open source at [github.com/superlinked/sie](https://github.com/superlinked/sie).
