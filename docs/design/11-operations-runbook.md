# 11 - Operations Runbook

**Document ID:** EP-OPS-011
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Tech Lead
**Reviewers:** On-call, Demo Operator
**Version date:** 2026-12-05

---

## 1. Purpose

How to install, run, observe, stop, recover, and demo ErasureProof on the target machine. Commands are the intended interface; this runbook is normative for the demo and must be updated when a command changes.

---

## 2. Target environment

| Item | Value |
|---|---|
| OS | Windows 11 native (no Docker, no WSL) |
| Shell | PowerShell 7 |
| Python | 3.12, provisioned by `uv` into `.venv` |
| Node | 26 (tooling only) |
| Database | SQLite (`sandbox/oscar.sqlite`) |
| SIE | `https://api.superlinked.com`, serverless |
| App under repair | `django-oscar` at `.repos/django-oscar`, commit `9d1f73c00b6bc7d51ba057be3f79634d01e26d0d` |
| Model config | `config.yaml` |

---

## 3. First-time setup

```powershell
# 1. Toolchain
uv python install 3.12
uv sync

# 2. Secrets
Copy-Item .env.example .env
# edit .env and set SIE_API_KEY

# 3. App under repair (skip if .repos/django-oscar exists)
git clone --filter=blob:none https://github.com/django-oscar/django-oscar.git .repos/django-oscar
git -C .repos/django-oscar checkout 9d1f73c00b6bc7d51ba057be3f79634d01e26d0d

# 4. Fixture, live order, and stores
uv run ep fixture        # seeds Alice, Bob A/B, Carol, Dave, basket, address
uv run ep app up         # starts Oscar on http://127.0.0.1:8000 (optional)
uv run ep leak --email alice.murphy@example.test   # one real order; writes the log leak
uv run ep gold           # freeze eval/gold.jsonl from the post-order state

# 5. Smoke test
uv run ep test           # unit + contract
uv run ep verify         # offline check of the last saved run (may be empty on first run)
```

`uv run ep` is the primary interface. This Windows machine has no `make`; optional `make` aliases mirror these commands where make is installed.

### 3.1 Environment variables

| Variable | Required | Default | Meaning |
|---|---|---|---|
| `SIE_API_KEY` | yes (live) | - | SIE serverless key |
| `SIE_BASE_URL` | no | `https://api.superlinked.com` | endpoint; set to `http://localhost:8080` for self-hosted |
| `FRONTIER_API_KEY` | yes (live) | - | planner and synthesizer key |
| `FRONTIER_BASE_URL` | no | provider default | OpenAI-compatible endpoint |
| `FRONTIER_MODEL` | no | pinned in config | model ID; must match the manifest |
| `EP_APP_BASE_URL` | no | `http://127.0.0.1:8000` | running Oscar for `ep leak` |
| `EP_KILL` | no | `0` | `1` halts all writes immediately |
| `EP_ALLOW_WRITES` | no | `1` | `0` forces read-only mode |
| `EP_APPROVAL_MODE` | no | `interactive` | `interactive` or `token` |
| `EP_CASE` | no | `alice` | default case |
| `EP_MAX_PATCH_ATTEMPTS` | no | `3` | revert threshold |

Never commit `.env`. `.gitignore` covers it; `.env.example` documents the keys.

### 3.2 If the SIE key is missing

The key is the only hard blocker for a measured run. In order:

1. **Serverless key.** Sign up at `console.superlinked.com`, put the key in `.env`, run `uv run ep warm`. This is the supported path.
2. **Self-hosted SIE.** `pip install "sie-server[local]"`, then `sie-server serve` on `http://localhost:8080`; set `SIE_BASE_URL` to that endpoint and leave `SIE_API_KEY` blank. Pre-warm only the four critical models. The capability gate records `self_hosted` in the manifest. Expect slower first calls; the same `Retry-After` handling applies.
3. **Recorded cassettes.** If neither works, run `--offline` from saved responses. Every number is labelled `replayed` in the ledger and in the report, and the README says the run was replayed. This is a last resort, not a substitute for a live run.

A live run with a self-hosted server is still a live SIE run. A cassette run is not, and must never be described as one.

---

## 4. Daily commands

| Command | Does | Writes? |
|---|---|---|
| `uv run ep fixture` | recreate synthetic stores idempotently | yes (fixture only) |
| `uv run ep scan` | scan all stores for the current case user | no |
| `uv run ep map` | print the store map | no |
| `uv run ep plan` | show the planner's store order and hypotheses | no |
| `uv run ep leak` | place one real order and show the log leak | yes (log) |
| `uv run ep gold` | freeze the gold set and print its hash | yes (`eval/`) |
| `uv run ep mcp --serve` | serve the tool surface to an external MCP client | no |
| `uv run ep demo` | run the full agent loop on `$EP_CASE` | yes, approved |
| `uv run ep case alice` | run one case | yes, approved |
| `uv run ep case bob --confirm <email>` | resume a `needs_input` run with an audited confirmation token | yes, approved |
| `uv run ep ablation` | run both SIE modes and compare | yes, fixture only |
| `uv run ep mutate` | reintroduce each fixed bug and require the test to fail | scratch copy only |
| `uv run ep test` | unit, contract, integration | no |
| `uv run ep verify` | offline re-derivation of the saved run | no |
| `uv run ep ledger` | print the call tree | no |
| `uv run ep audit` | print writes, approvals, refusals | no |
| `uv run ep stop` | set kill switch / abort the run | stops writes |
| `uv run ep restore` | restore stores from the fixture snapshot | yes |
| `uv run ep clean` | delete runs and caches | yes |

---

## 5. Running a case

```powershell
$env:EP_CASE = "alice"
uv run ep demo
```

Expected stream (abridged):

```
[plan]     case=alice user=1042 stores=6
[scan]     S1 5 tables hit | S2 3 lines | S3 1 row | S4 1 queued | S5 1 key | S6 1 entry
[delete]   app path: auth_user.delete(1042)
[scan]     survivors: S1=4 S2=3 S3=1 S4=1  => 9 raw, 4 stores
[trace]    S1 -> order_order.guest_email | order_shippingaddress | order_ordernote.message | customer_productalert.email
[trace]    S2 -> communication/utils.py:133
[trace]    S3 -> dashboard/orders/views.py:377 | S4 -> outbox queue
[repair]   9 edits, 4 tests proposed
[approve]  operator approves (interactive)
[apply]    4 patches applied
[test]     suite green; new tests fail on revert
[verify]   S1=0 S2=0 S3=0 S4=0 | S5=0 | S6 retained_until
[receipt]  status=partial survivors 4->0 (reachable P0)
```

`uv run ep demo` refuses to run if `SIE_API_KEY` is missing in live mode; use `--offline` with cassettes for rehearsal.

---

## 6. Approvals

| Action | Approval required | How |
|---|---|---|
| Read/scan | no | - |
| Apply patch | **yes** | interactive `y` or `--approval-token <id>` |
| Delete existing rows | **yes** | same, with the exact predicate echoed |
| Open PR | **yes** | same |
| Purge backup | **yes + hold check** | same |
| Kill switch | no | immediate |

The approval prompt always shows: action, target, predicate, number of affected rows/files, diff hash. An approval is bound to that exact diff hash; changing the diff invalidates it.

---

## 7. Failure playbook

| Symptom | Likely cause | Action |
|---|---|---|
| `SIE_API_KEY missing` | `.env` not set | set key; do not run live without it |
| `503 MODEL_LOADING` | cold start | wait `Retry-After`, retry; cache will hold |
| `429` | rate limit | back off, batch, rerun |
| `guard_unavailable` | guard model down | run stops by design; retry later or mark case blocked |
| `StoreUnreachable: S6` | mock 403 | expected in demo; receipt marks `not_verified` |
| `DeleteRefused: hold` | legal hold | expected; verify only non-held data deleted |
| `PatchRejected: path` | allowlist | fix the path; never widen the allowlist for a demo |
| `TestsFailed x3` | bad patch | auto-revert; inspect `diff.patch`; try next candidate |
| `IdentityConflict` | two users match | expected for Bob; ask; do not guess |
| `KillSwitchActive` | `EP_KILL=1` | unset after inspecting audit log |
| `verify: hash mismatch` | artifact edited | restore from `runs/`; never hand-edit a receipt |

---

## 8. Kill switch

```powershell
$env:EP_KILL = "1"     # checked before every write
uv run ep stop              # also aborts a running process
```

Behaviour: the current tool call completes or aborts safely; no new writes start; the receipt records `halted_by_operator`. The kill switch is tested in CI and demonstrated live.

---

## 9. Rollback

| What | How |
|---|---|
| Code patches | `git diff > backup.patch; git checkout -- <paths>` or `git apply -R` |
| Stores | `uv run ep restore` from `sandbox/fixture-snapshot/` |
| Runs | delete `runs/<case>/<ts>` (never edit it) |
| Branch | `git reset --hard <pre-run-sha>` **only** with approval (destructive) |

The demo always runs on a disposable branch. `main` is never patched live.

---

## 10. Demo-day checklist

**T-60 minutes**

- [ ] `.env` present, `SIE_API_KEY` valid.
- [ ] `uv run ep fixture` clean.
- [ ] Pre-warm the SIE models (seven roles across extract, encode, score, generate); confirm `GET /v1/models`.
- [ ] `uv run ep case alice` once, confirm 4 → 0.
- [ ] Confirm `warehouse_export.json` is staged for the surprise.
- [ ] Confirm the mock S3 returns 403.
- [ ] Terminal font large; logs colourised; no secrets visible.
- [ ] Fallback recording open in a second window.

**T-10 minutes**

- [ ] `EP_KILL=0`, `EP_ALLOW_WRITES=1`.
- [ ] Close background jobs.
- [ ] Say the safety line: synthetic data, local only.

**During**

- [ ] Narrate the plan → evidence → diff → test → receipt arc.
- [ ] If a live call fails, switch to the recorded run and say so. Do not improvise a success.

**After**

- [ ] Save the run; `uv run ep verify` once more.
- [ ] Leave the repo on the disposable branch; do not merge.

---

## 11. Observability during operations

| Need | Where |
|---|---|
| What did the agent do? | `runs/<case>/<ts>/ledger.json` |
| Who approved what? | `audit.jsonl` |
| Why is a store missing? | `receipt.not_verified[]` |
| Was the guard tripped? | `quarantine.json` |
| What changed in code? | `diff.patch` |
| Is the claim real? | `uv run ep verify` |

---

## 12. Escalation

| Condition | Escalate to | Within |
|---|---|---|
| Safety test failing | Security Lead | immediately |
| Proof/verify failing | QA Lead | same block |
| SIE unavailable | AI Engineer | 15 min |
| Demo failure | Project Lead | immediately |
| Secret exposure | Security Lead | immediately; rotate |

---

## 13. Maintenance

- Update pinned model IDs only through the swap procedure in [`05-sie-integration.md`](05-sie-integration.md#11-model-swap-procedure).
- Re-run `uv run ep ablation` after any model or prompt change; numbers may move.
- Keep `verified-run/` immutable; a new run is a new directory.
- Re-read this runbook before every demo; it is the operational contract.
