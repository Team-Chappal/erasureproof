# Track 2 prior art, read at the mechanism level — and the five seams left

Companion to `research/TRACK-LANDSCAPE.md` (breadth) and `research/REPORT.md` (commercial + papers). This file answers one question: **given everything already built, what could we build that isn't a re-run?**

All stars are GitHub API values on 2026-12-02. Mechanisms are quoted from READMEs I actually read, not inferred.

---

## 1. The projects that matter, by what they *prove*

### Tier 1 — they already ship "proof" as the deliverable

| Project | ★ | Mechanism (quoted / paraphrased from README) | What it measures | What it leaves open |
|---|---|---|---|---|
| [garrytan/gstack](https://github.com/garrytan/gstack) | 143,249 | `/gstack-ship` appends a footer **bound to the exact commit SHA**: `(1be3d56: reviewed, second-model reviewed, tests run)`. Each token is *omitted* unless a head-bound JSON record proves it. No valid record → **the footer is removed entirely** rather than left stale. Verify with `gstack-ship-receipt read --check-prose` (exits 0 only if counts match). Guard caught 98.1% of 948 destructive commands replayed from 254,322 real ones. | Skill effectiveness vs plain Claude (its own public evals); `/review` +22.6 pts on 42 known blocking bugs | **`tests run` only means CI was green on that tree — never that the change caused the bug to vanish.** No fail-on-base/pass-on-head. No SIE. No rate of false claims. |
| [gmickel/flow-next](https://github.com/gmickel/flow-next) | 736 | "Agents generate. **Flow-Next proves.**" Given "This fails: …" it "**turns the failure into a failing test, fixes the cause, and shows you the test going from red to green**." Routes work by type, second-model review when risk warrants. | Speed vs plain agent; review/QA widening the gap | The red→green witness is shown **per happy-path case**. It does not report how often a witness *cannot* be built, nor score abstention. No SIE. |
| [FailproofAI/failproofai](https://github.com/FailproofAI/failproofai) | 10,493 | Runtime hooks into 12 harnesses; **policy checks on every tool call**, Rust daemon, "~0.7 ms p50 per policy check"; 37% → 69% task success "on failures a policy recognised" | Success rate lift from policy enforcement | Enforces **process policy**, not behavioural proof. "Recognised" failures only — the unknown-failure rate is the interesting part and it isn't the headline. |
| [NVIDIA/SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator) | 4,764 | CI gates for agent skills: quality, security, overlap, compatibility, and **"compare runs with and without a skill"** | With/without delta — the same A/B shape our brief demands | Evaluates *skills*, not code changes. No witness that a fix is causal. |
| [claw-eval/claw-eval](https://github.com/claw-eval/claw-eval) | 959 | 300 **human-verified** tasks, 2,159 rubrics; primary metric **Pass^3** explicitly "to eliminate luck"; leaderboard + public traffic data | Agent reliability across 9 categories | An eval **harness**, not an agent. Pass^3 is a technique we should steal. |

### Tier 2 — repair/debug agents with published numbers

| Project | ★ | Number it claims | Note |
|---|---|---|---|
| [Kodezi/Chronos](https://github.com/Kodezi/Chronos) | 4,959 | 80.33% SWE-bench Lite · 67.3% autonomous debugging · 89% human preference · 40% time reduction | "debugging-first LM"; model, not workflow |
| [AutoCodeRover](https://github.com/AutoCodeRoverSG/auto-code-rover) | 3,108 | 46.20% SWE-bench Verified · 24.89% full SWE-bench | structure-aware; last updates 2024 |
| [SWE-agent](https://github.com/SWE-agent/SWE-agent) | 20,910 | the original issue→patch harness | its tests are the done-check |
| [qodo-ai/qodo-cover](https://github.com/qodo-ai/qodo-cover) | 5,693 | coverage-increasing test generation | **Unmaintained since 2025-06-15** — the OSS incumbent in test-gen is dead |
| [Tracer-Cloud/opensre](https://github.com/Tracer-Cloud/opensre) | 17,506 | "reads the failed run, traces the cause and pushes a fix for you to review" | self-hosted, own models, public alpha |
| [Tommy-yw/RunbookHermes](https://github.com/Tommy-yw/RunbookHermes) | 515 | evidence-driven RCA → approval + checkpoint + dry-run → **verify recovery** → distill runbook/eval case | genuinely closest to our loop shape, in SRE |

### Tier 3 — the meta layer (where the stars actually are)

- **Harness engineering**: [AHE](https://github.com/china-qijizhifeng/agentic-harness-engineering) 992★ — 10 evaluate→analyze→improve iterations lift Terminal-Bench 2 pass@1 69.7%→77.0% (rank 3 on TB2 at 84.7%). [meta-harness](https://github.com/stanford-iris-lab/meta-harness-tbench2-artifact) 1,263★ — 76.4% on TB2. [llm-space](https://github.com/deer-flow/llm-space) 2,177★ — inspect/replay every harness step.
- **Eval infrastructure**: [harbor](https://github.com/harbor-framework/harbor) 7,654★ — official harness for [Terminal-Bench 2.0](https://github.com/harbor-framework/terminal-bench-1) (2,630★), thousands of parallel environments.
- **Data generation**: [SWE-smith](https://github.com/SWE-bench/SWE-smith) 840★ (NeurIPS 2025 D&B Spotlight) — **turns any repo into a SWE-gym** by injecting bugs and keeping tasks that break ≥1 unit test. **Requires Docker — unusable on our machine**, but the *technique* is the important part.
- **Benchmarks that define "proof"**: [SWE-bench](https://github.com/SWE-bench/SWE-bench) 6,282★ · [commit0](https://github.com/commit-0/commit0) 194★ (library from scratch) · [SWE-Lancer](https://github.com/openai/SWELancer-Benchmark) 1,429★.

### The two papers that already own the thesis

- [SWT-Bench](https://arxiv.org/abs/2406.12952) — issue→reproduction-test benchmark; "generated tests are an effective filter for proposed code fixes, **doubling the precision of SWE-Agent**".
- [Green CI, Swallowed Errors](https://arxiv.org/abs/2612.02421) (2026-12-01) — agents kept the bug while CI went green in **9.7–51.5%** of traps; an executable witness cut it to **0.0–6.0%**; concludes "**pipelines should test it directly**".

---

## 2. The three walls

**Wall 1 — the mechanism is taken.** Red→green witness: flow-next. Commit-bound evidence footer: gstack. Policy enforcement: failproofai. Skill A/B: SkillEvaluator. Bug injection: SWE-smith. If our pitch is "we attach a test that proves the fix", we are the fourth implementation of a known idea.

**Wall 2 — nobody measures the base rate.** Every project above demonstrates the *happy path*: a witness that worked, a footer that validated, a policy that fired. None reports **how often a claim cannot be substantiated** — the rate at which an agent says "fixed" and no witness exists. That is the number the Green CI paper implies must exist and the number no product publishes. It is also, conveniently, exactly what the brief asks for: "A number you measured".

**Wall 3 — zero SIE.** Every project here is a Claude Code skill pack, a Rust daemon, or a research harness. Not one uses SIE. That is not a scoring technicality for us; it is the one axis on which we are structurally first, because the hackathon *forces* it.

Add the grader's own words (brief line 114): "**'The model said it's fixed' doesn't count as proof.**" The organisers have told us the discriminating axis. Our job is to be the only submission that measures that axis instead of asserting it.

---

## 3. Five things we could build, ranked

### A. The Witness Gate — *recommended*
**Pitch:** a gate that sits between a coding agent and a merge. Every claimed fix must ship a witness: a test (or executable check) that **fails on the base commit and passes on head**, run in isolation on a clean tree, ≥3 times to defeat flakiness. No witness → the claim is downgraded to "unproven", and the PR says so in a machine-readable record.
**The number:** over N real bugs reconstructed from a real repo's history — **claimed-fix rate vs verified-fix rate**, plus the abstention rate ("cannot reproduce"). E.g. "of 12 agent claims, 4 had no witness; with the gate, 0 unproven changes reached the branch."
**SIE role (load-bearing, 5 primitives):** extract the bug's reproduction facts from issue/commit text; classify failure type to pick a witness strategy; embed+rerank candidate test files and suites; generate the witness; **guard** the tool call that touches the shared branch. Plus `sie-mcp` for the tool layer the brief asks for.
**Nearest incumbent:** flow-next (mechanism) + gstack (record format). We differ by: base-vs-head causality, abstention as a scored outcome, the measured rate, and SIE.
**Data:** free and real — clone a 50k+ line repo, mine regression-fix commits (test file + source file changed together), revert the source, ask the agent to re-fix, gate the claim. **No Docker needed** (Node/Python test runners only).
**Demo risk:** medium — depends on mining clean instances, but 12–20 is enough for a number.

### B. Proof-carrying review
**Pitch:** every blocking review comment must carry an executable repro, or it is demoted to "suspicion". Number: **precision of blocking comments with vs without the witness requirement** on 3 real PRs from history.
**Nearest incumbent:** gstack `/review`, CodeRabbit, Greptile. **Risk:** hit-rate on finding real bugs via review is unpredictable; a weak PR makes the whole demo thin. Also closer to "another review bot".

### C. Abstention-calibrated CI triage
**Pitch:** given a red run, decide flaky vs real regression vs infra, and **say "don't know" when it doesn't know**. Number: triage accuracy + calibration of abstention; SIE extracts the error line from logs and reranks similar past failures.
**Nearest incumbent:** opensre (17.5k), Trunk/BuildPulse commercially. **Risk:** fetching real CI logs is fiddly, and the differentiator ("calibration") is hard to make vivid in five minutes.

### D. A guard that measures itself
**Pitch:** SIE-classifier guard on coding-agent shell commands; measure catch rate on a replayed corpus and false-positive rate on harmless commands.
**Risk:** this is *precisely* gstack's published headline (98.1% of 948 destructive commands from 254,322 replayed). Any judge who knows it will read ours as a re-implementation. **Keep as a supporting capability inside A, not as the project.**

### E. Migration with behavioural witnesses
**Pitch:** port a module function by function; each ported function must first acquire a witness derived from the old implementation; measure ported-with-witness vs without-context ablation.
**Nearest incumbent:** cookbook's migration recipe, Moderne, AWS Transform. **Risk:** the brief's migration example is the most likely thing other teams pick, and toolchains (JDK, Rust) are heavy on this Windows box. Skip.

---

## 4. Why A, in one paragraph

A is the only option where the *number is guaranteed to exist* regardless of model quality: some claims will lack a witness, and that fact is the deliverable. It uses real history (brief line 111), it is inherently "check its own work" (line 114), it produces a measured number with an SIE ablation (line 121), it needs a blocked destructive action and an approval gate anyway (line 115), and its three demo cases can all come from one repo's real commits (line 119). It is also the only one of the five where a *bad* result is still a good demo — "5 of 12 claims were unproven" is the most honest and most memorable slide in the room, and it is precisely what the Green CI paper says the industry needs.

The one idea worth stealing outright: **claw-eval's Pass^3** — run every witness three times, because a test that passes by luck is not a proof. That single decision makes our number credible.

---

## 5. Five-day shape (starting 2026-12-02, deadline 2026-12-07)

1. **Day 1** — clone a real ≥50k-line repo with a healthy test suite; write the miner that extracts candidate regression fixes (source+test changed in one commit, test still passes on head). Produce 12–20 verified instances. *This is the riskiest step; if the miner yields <10, switch repos that day.*
2. **Day 2** — the harness: revert source, run base (expect the instance's test to fail), run agent, capture claim, attempt witness, run head ×3, emit the machine-readable record. Wire SIE extraction + classification + rerank.
3. **Day 3** — the gate and the safety layer: allowlist, human approval before touching the branch, destructive-action block via SIE guard, immutable log. Record the "cannot reproduce" path.
4. **Day 4** — run all instances with SIE on and off; compute claimed vs verified, abstention, and the ablation. Freeze the numbers into `score.py` so every README figure re-derives.
5. **Day 5** — README's first four lines, three end-to-end cases on video, `make verify`, licence, the republish line, submission.

**Blocked on:** `SIE_API_KEY`. Nothing in step 2 onward can be validated without it, and cold starts on unfamiliar models eat a day (503 `MODEL_LOADING` + `Retry-After`). Everything up to the miner is local and can start now.
