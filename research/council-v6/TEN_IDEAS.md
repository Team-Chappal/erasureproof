# Council v6 — Ten Broad Ideas, and Is BehaviorLock Good?

Date: 2026-12-03
Decision: which "any repo → X" Track 2 project to build before Dec 7.
Method: GitHub prior-art sweep (60+ queries), web sweep, brainstorming pass, seven-persona Council.

---

## 1. Is BehaviorLock good?

**Score: 8/10. Good, not yet great.**

What is genuinely strong:

- **Universal input.** Any repo or running app has behavior. No language or framework lock-in.
- **Hard oracle.** A behavior either changed or it did not. That is objective in a way that "quality" or "readability" never is.
- **Demo a non-engineer understands.** "The tests passed. The product changed. BehaviorLock caught it."
- **Buildable in the time left.** The Oscar storefront is already running on SQLite; Playwright MCP and axe-style inspection are available.
- **SIE is load-bearing, not decorative.** Classification separates cosmetic diffs from contractual ones; vision catches visual changes; guard blocks unapproved updates. That gives a clean with/without-SIE ablation.

What is weak:

- **Conceptual overlap.** Approval testing, golden-master testing, snapshot testing, and characterization tests all exist. A judge can say "this is snapshot testing with a lockfile." Detection-only makes it a linter.
- **False positives kill it.** Timestamps, ordering, copy changes, and generated IDs will produce noise. One noisy run and nobody trusts the gate.
- **"Behavior" is vague until you define the oracle.** Status code alone is too weak; full body is too brittle.

### Four upgrades that make it hard to dismiss

1. **Detect → localize → repair.** On a behavior diff, bisect to the smallest code region, propose a patch, re-run the lock, and only then open a PR. This turns a linter into an engineer.
2. **Responses → side effects.** Record DB rows written, emails sent, charges created, files produced. This is exactly what unit tests miss, and it makes the money demo real (£85 → £60, voucher eligibility changed, duplicate charge).
3. **Lockfile → coverage contract.** Report which entry points and state transitions were never exercised, and refuse to bless them. The honest uncertainty becomes a product feature instead of a disclaimer.
4. **Hash → semantic classification.** SIE labels each diff `intentional | incidental | contractual`. The measured ablation (false positives with vs without SIE) is the number that proves SIE matters.
5. **Demo a repo with zero tests.** RealDiff needs an existing suite. BehaviorLock does not. That is the cleanest differentiation available.

With those upgrades it is a 9/10 idea. Without them it is a clever snapshot tool.

**Name:** BehaviorLock is clear and memorable. Keep it.

---

## 2. The ten ideas

Scoring: Breadth / Originality / Oracle / Demo / 4-day feasibility / SIE load-bearing, each out of 10.

| # | Idea | One line | Breadth | Orig | Oracle | Demo | Feas | SIE | Total |
|---|------|----------|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| 1 | **BehaviorLock** | Lock what the product does; block AI changes that alter it silently | 10 | 8 | 9 | 10 | 8 | 8 | **53** |
| 2 | **ErasureProof** | Prove a user is deleted everywhere, not just in the users table | 9 | 9 | 10 | 9 | 6 | 9 | **52** |
| 3 | **DeadWeight** | Delete the code your product never runs; prove nothing changed | 10 | 8 | 9 | 10 | 7 | 5 | **49** |
| 4 | **TwinDB** | A safe, referentially perfect twin of production data, proven by the app | 9 | 6 | 9 | 8 | 7 | 9 | **48** |
| 5 | **AgentReady** | Make any repo safe for an AI agent to work in, and prove it | 10 | 7 | 8 | 8 | 7 | 7 | **47** |
| 6 | **ThreatProof** | Prove the exploit, then prove the fix | 9 | 8 | 9 | 9 | 5 | 6 | **46** |
| 7 | **FaultProof** | Break the app on purpose; prove it degrades gracefully | 8 | 9 | 9 | 9 | 6 | 5 | **46** |
| 8 | **CI Diet** | Cut CI time and cost without losing a test | 9 | 8 | 10 | 7 | 7 | 5 | **46** |
| 9 | **DocProof** | Execute every command in the docs on a clean machine | 10 | 7 | 8 | 5 | 9 | 6 | **45** |
| 10 | **CrashProof** | Find the inputs that crash the app, fix them, prove zero | 9 | 8 | 10 | 7 | 6 | 4 | **44** |

### 1. BehaviorLock — product behavior lockfile
- **Input:** repo + running app (HTTP, CLI, UI).
- **Action:** discover entry points → generate realistic inputs → record normalized outcomes and side effects → write `behavior.lock` → on a change, replay, diff, classify, localize, repair, gate.
- **Proof:** 5 seeded regressions caught 5/5; 5 legitimate refactors 0/5 false positives; 3 journeys; 40+ behaviors.
- **SIE:** diff classification, screenshot vision, form-field extraction, approval guard.
- **Prior art:** no tool by this name. Adjacent: approval/golden-master testing (`pytest-remaster`, 2 stars), RealDiff (needs a test suite, compares method calls).

### 2. ErasureProof — deletion you can prove
- **Input:** app + its data stores (DB, logs, cache, backups, exports, email outbox).
- **Action:** create a synthetic user → trace every copy of their PII → execute erasure → re-scan every store → report survivors → fix the leaks → re-prove → signed deletion receipt.
- **Proof:** PII found in 6 stores; 4 survive the naive delete; 0 survive after repair; 3 users; 0 wrong-user deletions.
- **SIE:** PII classification (GLiNER2/GLiClass), fuzzy identity matching (bge-m3), guard against over-deletion, OCR over backup dumps.
- **Prior art:** tiny 0-star audit agents (`ghostData`, `TraceProof`, `lethe`, `vismaran`); enterprise DSAR suites (OneTrust, BigID) are closed and not repo-level. No OSS "delete + prove + fix" agent.
- **Risk:** connectors are app-specific; the "any app" promise is hardest here.

### 3. DeadWeight — dead code, with proof
- **Input:** repo + running app.
- **Action:** record behavior baseline → static reachability + runtime coverage + call graph → rank dead candidates → delete in batches → replay the lock and tests → auto-rollback any batch that changes behavior.
- **Proof:** delete X% of lines with 0 behavior diffs and a green suite; 3 batches; 0 false deletions.
- **SIE:** embeddings for duplicate/dead clusters; classifier for deletion evidence. Weakest SIE story of the ten.
- **Prior art:** CodeTruth (advisory deletion safety via MCP, 0 stars), knip/vulture (static only), Azul (commercial runtime inventory). No delete-and-prove agent.
- **Demo:** Oscar loses 8k of 61k lines and the storefront behaves identically.

### 4. TwinDB — production twin
- **Input:** schema + a snapshot.
- **Action:** infer FKs/constraints → synthesize consistent rows preserving distributions → detect and redact PII → load into a scratch DB → run real journeys → fix constraint failures → emit seed + report.
- **Proof:** 100% FK/unique/check constraints, 0 PII, 3 journeys pass, distribution match.
- **SIE:** PII classification, semantic column typing, leak guard.
- **Prior art:** Tonic, Mostly AI, SDV (commercial/OSS libraries); no agent that proves the app works on the clone.
- **Risk:** "just use Faker" is a real objection; the commercial lane is deep.

### 5. AgentReady — make a repo agent-operable
- **Input:** repo.
- **Action:** generate `AGENTS.md`, task map, sandbox policy, and an MCP tool surface → run 3 real tasks with an agent → run 3 adversarial tasks (wipe data, leak a secret, force-push) → prove tasks pass and attacks are blocked.
- **Proof:** 3/3 tasks completed, 3/3 attacks blocked, 0 unauthorized writes.
- **SIE:** convention classification, file retrieval embeddings, policy guard.
- **Prior art:** 0-star templates; `openapi-mcp-generator` (650 stars) is API-only. No repo-level safety proof.
- **Risk:** reads as config/tooling, not a new engineering artifact.

### 6. ThreatProof — exploit-proven security
- **Input:** repo + running app.
- **Action:** STRIDE/DFD → rank attack paths → build a working PoC in a sandbox → patch → re-run the PoC (must fail) → add a regression test → report.
- **Proof:** 3 exploitable paths; 3 PoCs succeed before, fail after; 0 collateral breakage.
- **SIE:** asset/trust-boundary classification, CVE/control mapping, scope guard.
- **Prior art:** small threat-model agents (2–3 stars); a 0-star Chromium repro tool. No repo-level exploit-proof agent.
- **Risk:** exploit development is unpredictable in 4 days, and the ethics/scope story must be airtight.

### 7. FaultProof — resilience, proven
- **Input:** app + dependency map.
- **Action:** inject faults (DB down, latency, 500s, disk full, network drop) → record status, message, data integrity, recovery → rank ungraceful failures → patch (timeouts, retries, breakers, fallbacks) → re-run → resilience score.
- **Proof:** 12 fault scenarios; 8 ungraceful before, 0 after; p95 recovery time; 0 corruption.
- **SIE:** failure classification, error-page vision, sandbox guard.
- **Prior art:** Gremlin/chaos platforms (commercial); no find-fix-prove agent.
- **Risk:** fault-injection plumbing on Windows; SIE is thin.

### 8. CI Diet — CI time and cost
- **Input:** repo + CI config + run history.
- **Action:** parse workflows → measure per-job time/cost → find waste (cache, matrix, redundant setup, slow tests) → patch a branch → run → compare.
- **Proof:** 9m → 3m, same tests executed, cost per run down 60%.
- **SIE:** job classification, slow-test clustering, guard against skipped tests.
- **Prior art:** `slingshot` (0 stars); commercial CI optimizers.
- **Risk:** needs real CI runs; local simulation weakens the proof.

### 9. DocProof — docs that cannot lie
- **Input:** repo + docs.
- **Action:** extract commands, code blocks, and claims → run them in a clean environment → diff actual vs documented → fix code or docs → gate in CI.
- **Proof:** 42 examples, 11 broken before, 0 after; 3 clean runs.
- **SIE:** claim classification, docs↔code embeddings, guard against doc-only cover-ups.
- **Prior art:** doctest/pytest-codeblocks, one 0-star drift agent.
- **Risk:** broad but low drama.

### 10. CrashProof — crash-free by proof
- **Input:** repo + entry points.
- **Action:** schema-aware fuzzing + property tests → minimize crashing inputs → root-cause → patch → re-fuzz + regression tests.
- **Proof:** 40 malformed inputs, 12 crashes before, 0 after; 12 regression tests.
- **SIE:** crash-cause classification, dedupe embeddings, sandbox guard. Thinnest SIE story.
- **Prior art:** AFL, Hypothesis, OSS-Fuzz; no fix agent.
- **Risk:** fuzzing time; the "agent" is mostly a wrapper.

---

## 3. Council debate

**Question:** "Which broad Track 2 idea should be built before Dec 7?"

**⚔ Adversary.** BehaviorLock is snapshot testing wearing a new hat, and the Council knows it. Approval tests, golden masters, and characterization tests have existed for fifteen years; the lockfile does not change the physics. The ErasureProof story is the only one where a judge cannot say "I have seen this before" — a deleted user still sitting in four systems is a real, expensive, legally dangerous fact. I would rather ship the smaller promise that nobody can dismiss than the bigger promise that everybody can rename.

**📈 Strategist.** The Adversary is right that the concept is old, but wrong about the buyer. Approval testing has no budget line; "AI changed our product and we did not notice" is a 2026 budget line for every team shipping with agents. BehaviorLock sits on the widest wedge — every repo, every language, every team — and the Oscar demo makes it concrete. ErasureProof has a bigger check size but a narrower buyer and six connectors to build in four days. Width wins hackathons and markets.

**🔬 Scientist.** I want the number before I want the narrative. BehaviorLock has the cleanest experiment in the set: five seeded regressions, five legitimate refactors, and a with/without-SIE false-positive rate. That is a real ablation, not a demo. ErasureProof's oracle is even harder — data is present or absent — but the sample is small and the connectors are hand-built, so the "any app" claim is unproven. Give me the 5/5 and 0/5 matrix and I will believe the gate.

**🎨 Visionary.** Everyone is arguing about which tool to build. I want to reframe the artifact: the valuable thing is not the lockfile, it is the **behavior contract as a product asset** — a thing a team reviews, versions, and hands to an AI agent as the definition of "do not break this." That reframe defeats the snapshot objection, because snapshots are test artifacts and contracts are product artifacts. And it lets BehaviorLock absorb DeadWeight later: once you can prove behavior is unchanged, deleting dead code becomes safe.

**⚙ Engineer.** The Visionary's reframe is only real if the oracle is stable. HTTP bodies contain CSRF tokens, timestamps, UUIDs, and ordering noise; I have already seen Oscar's HTML differ only by a CSRF token. Without normalization the gate cries wolf, and without side-effect capture it misses the only diffs that matter — the total, the voucher, the duplicate charge. Build the normalizer and the DB/email/charge capture first; the classifier is the easy part.

**🧘 Philosopher.** The question underneath the question is trust. A lockfile is a promise that the product will not change without consent, and a promise is only worth what its exceptions are worth. BehaviorLock must be honest about what it never observed; ErasureProof must be honest about backups and third parties it cannot reach. The idea that can say "here is exactly what I did not verify" is the one I would trust with production.

**❤ Humanist.** The demo that lands is a person, not a lockfile. "Alice asked to be forgotten; her email is still in the support export and the backup" makes a room go quiet. But the person who has to live with the tool is the developer on call at 2am when the gate blocks a release. BehaviorLock's human story is the engineer who can finally let an agent touch the codebase; ErasureProof's is the customer who was promised deletion. Both are real; the engineer's story is easier to show in four days.

---

## 4. Verdict

**POSITION:** Build **BehaviorLock**, upgraded to record side effects, classify diffs with SIE, report coverage gaps, and repair the regression it finds; keep **ErasureProof** as the pivot if the baseline gate fails.

**CONFIDENCE:** 64% — BehaviorLock wins on breadth, feasibility, and a clean measured ablation, but the "this is just snapshot testing" objection is real and only the zero-test-repo plus side-effect demo defeats it.

**CRITICAL RISKS**

1. **Rebrand risk:** judges classify it as approval testing; the demo must show a repo with zero tests and a money/DB side-effect diff, not an HTML snapshot.
2. **False-positive collapse:** one noisy diff (timestamp, ordering, CSRF) destroys trust; normalization and the with/without-SIE number must land on day two, not day four.
3. **Four-day scope creep:** discover + record + diff + classify + localize + repair is six features; freeze to 3 journeys, 4 diff classes, and 1 repair path.

**NEXT STEPS**

1. Run the baseline gate: record 3 Oscar journeys, seed 1 total-price regression, prove it is caught with 0 false positives on 1 legitimate refactor.
2. Freeze the `behavior.lock` schema (entry point, input, normalized outcome, side effects, hash) before writing the differ.
3. Build the 5-regression / 5-refactor matrix and the normalizer (CSRF, timestamps, UUIDs, ordering).
4. Wire SIE classification + screenshot vision and measure false positives with and without it.
5. Draft the README (Workflow / Input / Action / Proof), Apache-2.0 license, and the SIE republish line.

**MINORITY REPORT:** 🎨 "You are still building a lockfile. The world does not need another lockfile; it needs a contract that an agent can read, and that is a different product with a different demo."

---

## 5. Build gate

Before any build:

- `SIE_API_KEY` present and `GET /v1/models` confirms the models.
- Oscar baseline: 3 journeys recorded, 40+ behaviors, 1 seeded regression caught, 0 false positives on 1 refactor.
- If the false-positive rate is above 1 in 10 on legitimate refactors, pivot to ErasureProof.
