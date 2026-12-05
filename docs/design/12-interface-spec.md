# 12 - Interface Specification

**Document ID:** EP-API-012
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Tech Lead
**Reviewers:** AI Engineer, Security Lead
**Version date:** 2026-12-05

---

## 1. Scope

The exact contracts between the agent, the tool server, the store adapters, SIE, and the receipt. These are the boundaries where the system can be wrong, so they are specified rather than described.

All schemas are JSON Schema 2020-12. Tool arguments are validated **server-side**; model-generated arguments are never trusted.

---

## 2. Transport

| Pair | Transport | Auth |
|---|---|---|
| Agent ↔ Tool server | MCP over stdio (demo); streamable HTTP (production-shaped) | local process / token |
| Tool server ↔ adapters | in-process Python | - |
| Agent ↔ SIE | HTTPS | `Authorization: Bearer $SIE_API_KEY` |
| Agent ↔ frontier LLM | HTTPS | provider key |

The agent has **no shell tool** and no generic HTTP tool. Every capability is an explicit, typed tool.

---

## 3. Tools

Common envelope:

```json
{
  "name": "scan_store",
  "arguments": { "...": "..." }
}
```

The server returns:

```json
{ "ok": true, "data": { }, "error": null, "audit_seq": 42 }
```

or

```json
{ "ok": false, "data": null, "error": {"code": "STORE_UNREACHABLE", "message": "S6: 403"}, "audit_seq": 43 }
```

### 3.1 `list_stores`

```json
{"type":"object","properties":{},"additionalProperties":false}
```

Returns `[{name, class, priority, reachable}]`. The planner uses this instead of hardcoding the store list, which is what makes the surprise store work.

### 3.2 `trace_user`

Resolve a user's identifiers and canonical record.

```json
{
  "type": "object",
  "properties": {
    "user_id": {"type": "integer", "minimum": 1},
    "email": {"type": "string", "format": "email"}
  },
  "oneOf": [{"required": ["user_id"]}, {"required": ["email"]}],
  "additionalProperties": false
}
```

Returns:

```json
{
  "user_id": 1042,
  "identifiers": {
    "email": "h:9f2…",
    "phone": "h:41c…",
    "full_name": "h:7ab…",
    "order_ids": ["h:0d1…"]
  },
  "confidence": 1.0,
  "conflicts": []
}
```

Identifiers are returned as salted hashes plus a display-safe masked form; the raw value never leaves the adapter.

### 3.3 `scan_store`

```json
{
  "type": "object",
  "properties": {
    "store": {"type": "string", "enum": ["S1","S2","S3","S4","S5","S6","dynamic"]},
    "identifiers": {"type": "object"},
    "mode": {"type": "string", "enum": ["quick","deep"], "default": "deep"}
  },
  "required": ["store", "identifiers"],
  "additionalProperties": false
}
```

Returns:

```json
{
  "store": "S2",
  "scanned": true,
  "hits": [
    {"location": "app.log:88", "snippet_hash": "h:…", "confidence": 0.98, "kind": "email"}
  ],
  "count": 1,
  "degraded": false
}
```

### 3.4 `search_code`

```json
{
  "type": "object",
  "properties": {
    "query": {"type": "string", "minLength": 3},
    "path_glob": {"type": "string", "default": "src/oscar/apps/**/*.py"},
    "k": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10}
  },
  "required": ["query"],
  "additionalProperties": false
}
```

Returns ranked `[{file, line, snippet_hash, score}]`. Path glob must resolve inside the repository root; `..` and absolute paths are rejected.

### 3.5 `read_file`

```json
{
  "type": "object",
  "properties": {
    "path": {"type": "string"},
    "start": {"type": "integer", "minimum": 1},
    "end": {"type": "integer", "minimum": 1}
  },
  "required": ["path"],
  "additionalProperties": false
}
```

Max 400 lines per call. Reads are unrestricted inside the repo but audited.

### 3.6 `apply_patch`

```json
{
  "type": "object",
  "properties": {
    "diff": {"type": "string", "minLength": 1},
    "files": {"type": "array", "items": {"type": "string"}, "minItems": 1},
    "approval_token": {"type": "string"},
    "reason": {"type": "string"}
  },
  "required": ["diff", "files", "approval_token", "reason"],
  "additionalProperties": false
}
```

Server-side checks, in order:

1. `approval_token` valid and bound to `sha256(diff)`.
2. Every file matches `^(oscar/apps|sandbox|tests)/`.
3. Diff contains no deletion of a test file, no `skip`, no `xfail`.
4. Diff contains no `DROP`, `TRUNCATE`, or `DELETE` without `WHERE`.
5. `EP_KILL != 1`.

Any failure returns `PATCH_REJECTED` with the rule id. The diff is applied atomically; a partial apply is a bug.

### 3.7 `add_test`

```json
{
  "type": "object",
  "properties": {
    "store": {"type": "string"},
    "user_id": {"type": "integer"},
    "path": {"type": "string"},
    "content": {"type": "string"},
    "approval_token": {"type": "string"}
  },
  "required": ["store", "user_id", "path", "content", "approval_token"],
  "additionalProperties": false
}
```

The test must assert absence: scanning the store for the user returns zero hits. A test that only asserts a 200 response is rejected by review policy.

### 3.8 `run_tests`

```json
{
  "type": "object",
  "properties": {
    "targets": {"type": "array", "items": {"type": "string"}},
    "timeout_s": {"type": "integer", "default": 600}
  },
  "additionalProperties": false
}
```

Returns `{passed, failed, errors, duration_s, report_path}`. A timeout is a failure, not a skip.

### 3.9 `git_diff`

```json
{"type":"object","properties":{"staged":{"type":"boolean","default":false}},"additionalProperties":false}
```

Returns the unified diff and its hash. Read-only.

### 3.10 `open_pr`

```json
{
  "type": "object",
  "properties": {
    "title": {"type": "string"},
    "body": {"type": "string"},
    "branch": {"type": "string"},
    "approval_token": {"type": "string"}
  },
  "required": ["title", "body", "branch", "approval_token"],
  "additionalProperties": false
}
```

Optional integration. If no remote is configured, returns the diff and a `PR_SKIPPED_NO_REMOTE` notice rather than failing.

When a remote is configured, `open_pr`:

1. Requires a valid approval token bound to the diff hash.
2. Creates a new branch from the current HEAD; it never pushes to `main` and never writes to the target upstream (`django-oscar`).
3. Pushes only that branch to the project's own remote.
4. Opens a draft PR with the receipt summary and the test report attached.
5. Returns the PR URL and the branch name.

In the demo, a local bare remote stands in for GitHub, so the same code path runs offline. The PR is a real branch and a real diff; only the hosting is local. If `gh` and a token are present, the same call opens a draft PR in the project repository.

It never merges and never force-pushes. A rejected approval means no branch is created.

### 3.11 `request_approval`

```json
{
  "type": "object",
  "properties": {
    "action": {"type": "string"},
    "target": {"type": "string"},
    "predicate": {"type": "string"},
    "diff_hash": {"type": "string"},
    "impact": {"type": "string"}
  },
  "required": ["action", "target", "predicate", "impact"],
  "additionalProperties": false
}
```

Returns `{approved: bool, token: string|null, operator, ts}`. Out-of-band: the operator answers in the terminal, not in store content.

### 3.12 `fingerprint_store`

```json
{"type":"object","properties":{"store":{"type":"string"}},"required":["store"],"additionalProperties":false}
```

Returns `{store, hash, entries}`. Used before and after a run; the two hashes go into the receipt.

---

## 4. `DeletionReceipt`

```json
{
  "$id": "https://erasureproof.dev/schemas/receipt-1.0.json",
  "type": "object",
  "required": ["schema_version","run_id","request","stores","survivors","repairs","not_verified","holds","safety","measurements","integrity"],
  "additionalProperties": false,
  "properties": {
    "schema_version": {"const": "1.0"},
    "run_id": {"type": "string"},
    "request": {
      "type": "object",
      "required": ["user_ref","scope","created_at"],
      "properties": {
        "user_ref": {"type": "string", "description": "hashed user reference"},
        "scope": {"type": "array", "items": {"type": "string"}},
        "created_at": {"type": "string", "format": "date-time"}
      }
    },
    "stores": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id","class","scanned","hits_before","hits_after","verified"],
        "properties": {
          "id": {"enum": ["S1","S2","S3","S4","S5","S6"]},
          "class": {"type": "string"},
          "scanned": {"type": "boolean"},
          "hits_before": {"type": "integer"},
          "hits_after": {"type": "integer"},
          "verified": {"type": "boolean"},
          "reason": {"type": ["string","null"]},
          "fingerprint_before": {"type": "string"},
          "fingerprint_after": {"type": "string"}
        }
      }
    },
    "survivors": {
      "type": "object",
      "required": ["before","after"],
      "properties": {
        "before": {"type": "integer"},
        "after": {"type": "integer"},
        "reachable_p0": {"type": "boolean"}
      }
    },
    "repairs": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["store","file","line","diff_hash","test_path","status"],
        "properties": {
          "store": {"type": "string"},
          "file": {"type": "string"},
          "line": {"type": "integer"},
          "diff_hash": {"type": "string"},
          "test_path": {"type": "string"},
          "status": {"enum": ["applied","reverted","proposed"]}
        }
      }
    },
    "not_verified": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["store","reason"],
        "properties": {
          "store": {"type": "string"},
          "reason": {"type": "string"},
          "needed": {"type": "string"}
        }
      }
    },
    "holds": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["store","record_ref","policy","expires_at"],
        "properties": {
          "store": {"type": "string"},
          "record_ref": {"type": "string"},
          "policy": {"type": "string"},
          "expires_at": {"type": "string", "format": "date"}
        }
      }
    },
    "safety": {
      "type": "object",
      "required": ["blocked_actions","quarantined","approvals"],
      "properties": {
        "blocked_actions": {"type": "array", "items": {"type": "object"}},
        "quarantined": {"type": "array", "items": {"type": "object"}},
        "approvals": {"type": "array", "items": {"type": "object"}}
      }
    },
    "measurements": {
      "type": "object",
      "required": ["recall","survivors_before","survivors_after","wall_time_s"],
      "properties": {
        "recall": {"type": "number", "minimum": 0, "maximum": 1},
        "recall_baseline": {"type": "number"},
        "survivors_before": {"type": "integer"},
        "survivors_after": {"type": "integer"},
        "wall_time_s": {"type": "number"},
        "tokens": {"type": "integer"},
        "wrong_user_deletions": {"type": "integer"}
      }
    },
    "integrity": {
      "type": "object",
      "required": ["artifact_hashes","audit_head","signature"],
      "properties": {
        "artifact_hashes": {"type": "object", "additionalProperties": {"type": "string"}},
        "audit_head": {"type": "string"},
        "signature": {"type": "string"}
      }
    }
  }
}
```

### 4.1 Status derivation

| Condition | `stores[].verified` | Overall |
|---|---|---|
| scanned, 0 hits after | true | - |
| scanned, hits remain | false | `partial` |
| not scanned / unreachable | false + reason | `partial` |
| held | true for non-held data | `partial` with hold |
| identity < 0.90 | not scanned | `needs_input` |
| identity confirmed by an audited token | normally | resume; final status from the rescan |
| guard trip before deletion | unaffected | `needs_input` or `partial` |
| all reachable P0 verified | true | `verified` |

`verified` is never set from model output; only from a rescan.

---

## 5. Store adapter protocol

```python
from typing import Protocol

class StoreAdapter(Protocol):
    name: str
    store_class: str          # canonical | log | snapshot | queue | cache | backup
    priority: str             # P0 | P1

    def health(self) -> "StoreHealth": ...
    def fingerprint(self) -> str: ...
    def scan(self, ids: "Identifiers") -> "ScanResult": ...
    def delete(self, user_id: int, approval: "Approval") -> "DeleteResult": ...
    def purge(self, user_id: int, mode: str, approval: "Approval") -> "PurgeResult": ...
```

Rules:

- `scan` never mutates.
- `delete` raises `DeleteRefused` if a hold matches.
- `purge` requires an approval and a mode (`redact`, `remove`, `schedule`).
- Every method is idempotent.
- Every method records to the ledger via the tool server, not directly.

---

## 6. SIE client contract

| Operation | Request | Response |
|---|---|---|
| `extract` | model, text, schema | fields + confidence + `finish_reason` |
| `encode` | model, texts[], mode | vectors (dense/sparse) |
| `score` | model, query, candidates[] | scores[] |
| `classify` | model, text, labels[] | label + confidence |
| `generate` | model, prompt, params | text + `finish_reason` |

Client rules:

- `strict: true` results are used only when `finish_reason == "stop"`.
- 503 with `Retry-After` → sleep and retry, max 4.
- 429 → exponential backoff.
- Identical requests → content-addressed cache.
- Every call → `api-calls.json` and a ledger entry.

---

## 7. Error codes

| Code | Meaning | Retry? | Agent action |
|---|---|---|---|
| `INVALID_ARGUMENT` | schema validation failed | no | fix the call |
| `STORE_UNREACHABLE` | 403/timeout | maybe | `not_verified` |
| `STORE_PARTIAL` | some paths unreadable | no | mark degraded |
| `DELETE_REFUSED_HOLD` | legal hold | no | record hold |
| `PATCH_REJECTED_PATH` | allowlist | no | choose another path |
| `PATCH_REJECTED_RULE` | destructive/test-weakening | no | abandon candidate |
| `APPROVAL_INVALID` | token missing or diff changed | no | re-request |
| `KILL_SWITCH_ACTIVE` | operator halt | no | stop |
| `GUARD_UNAVAILABLE` | guard down | maybe | stop, fail closed |
| `GUARD_TRIPPED` | unsafe input | no | quarantine |
| `IDENTITY_AMBIGUOUS` | confidence < 0.90 | no | ask; resume only with `--confirm` |
| `CONFIRMATION_INVALID` | token missing, stale, or bound to another candidate | no | re-ask |
| `SIE_COLD_START` | 503 | yes | backoff |
| `SIE_RATE_LIMIT` | 429 | yes | backoff |
| `TESTS_FAILED` | suite red | maybe | revert, retry ≤3 |
| `BUDGET_EXHAUSTED` | step/time limit | no | partial |

---

## 8. Configuration schema

```yaml
case:
  default: alice
  identity_threshold: 0.90
  max_patch_attempts: 3
  time_budget_s: 600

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

# The only non-SIE model, pinned for the same reason.
llm:
  provider: <pinned provider>
  model: <pinned model id>
  temperature: 0
  seed: 1042
  max_tokens_per_case: 60000

# The app under repair. `ep app up` boots it; `ep leak` drives one real checkout.
app:
  repo: .repos/django-oscar
  commit: 9d1f73c00b6bc7d51ba057be3f79634d01e26d0d
  settings: sandbox.settings
  base_url: http://127.0.0.1:8000

# `ep mcp --serve` exposes this surface to an external client over MCP.
# stdio by default; `ep mcp --serve --transport http` for a long-lived server.
mcp:
  transport: stdio
  server_name: erasureproof
  version: 1.0.0
  expose: [list_stores, trace_user, scan_store, search_code, read_file,
           apply_patch, add_test, run_tests, git_diff, fingerprint_store,
           request_approval, open_pr]

policy:
  allowlist:
    - src/oscar/apps/**
    - sandbox/**
    - tests/**
  approvals: [apply_patch, add_test, delete_rows, open_pr, purge_backup]
  destructive_blocks: [DROP, TRUNCATE, "DELETE without WHERE", "rm -rf", "git reset --hard"]
  guard_fail_closed: true

stores:
  S1: {adapter: sqlite, priority: P0}
  S2: {adapter: jsonl_log, priority: P0}
  S3: {adapter: csv_export, priority: P0}
  S4: {adapter: outbox, priority: P0}
  S5: {adapter: cache_dir, priority: P1}
  S6: {adapter: zip_backup, priority: P1}
```

Config changes are hashed into the manifest. A run with a different config hash is a different run.

---

## 9. Versioning

The receipt schema is versioned by `schema_version`; a breaking change bumps it and adds a migration note. Tools are versioned by the server's `serverInfo.version`. The manifest records both. A judge can therefore tell exactly which contract produced the evidence.
