# Hackathon-Aligned Scoring — Why 53 Was Not the Real Number

Date: 2026-12-03

## Correction

The 53 was **53/60** on a comparative screen across ten ideas (breadth, originality, oracle, demo, feasibility, SIE). That is 88% relative to the other nine.

Against the criteria in the official guidance, the absolute score is lower, because the screen weighted breadth and feasibility more than agent depth and SIE depth.

## The real rubric (100 points)

| Dimension | Weight | What earns points |
|---|---:|---|
| A. Agent depth and autonomy | 25 | planning, tool use, memory, self-correction, knowing when to stop |
| B. SIE depth and necessity | 20 | 3+ capabilities, each load-bearing, with a with/without ablation |
| C. Originality and differentiation | 20 | a new artifact, not a known pattern or a wrapper |
| D. Proof and self-verification | 15 | measured result, reproducible, honest uncertainty, a blocked action |
| E. Demo and audience | 10 | 3 real cases, a human story, broad reach |
| F. Feasibility and polish | 10 | works end to end by the deadline |

## Rescore

| Idea | A | B | C | D | E | F | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| BehaviorLock (as proposed) | 14 | 13 | 12 | 13 | 9 | 8 | **69** |
| BehaviorLock (upgraded) | 22 | 18 | 17 | 14 | 9 | 7 | **87** |
| ErasureProof (as proposed) | 18 | 18 | 17 | 14 | 9 | 5 | **81** |
| ErasureProof (mocked stores) | 23 | 19 | 18 | 15 | 9 | 8 | **92** |
| DeadWeight | 16 | 9 | 15 | 14 | 10 | 7 | **71** |
| ThreatProof | 22 | 12 | 16 | 14 | 9 | 4 | **77** |
| TwinDB | 15 | 16 | 11 | 13 | 8 | 7 | **70** |
| AgentReady | 19 | 13 | 12 | 12 | 8 | 7 | **71** |
| FaultProof | 18 | 8 | 15 | 13 | 9 | 6 | **69** |
| DocProof | 13 | 11 | 10 | 12 | 6 | 9 | **61** |
| CrashProof | 15 | 7 | 13 | 13 | 7 | 6 | **61** |
| CI Diet | 14 | 8 | 14 | 14 | 7 | 7 | **64** |

## Where BehaviorLock loses 31 points

- **Agent depth (14/25):** it is a fixed pipeline — discover, record, diff, classify, report. The model only classifies. There is no planning, no memory of past approvals, no self-correction, no stopping policy.
- **SIE depth (13/20):** classification, vision, and guard are filter roles. No retrieval, no rerank, no extraction. A judge can say "three API calls taped to a differ."
- **Originality (12/20):** approval testing, golden masters, and characterization tests are 15 years old. The lockfile is a rename until the zero-test and side-effect demos exist.
- **Proof (13/15):** strong oracle, but one noisy diff collapses trust.
- **Demo (9/10):** excellent.
- **Feasibility (8/10):** excellent.

## The six levers (worth ~26 points)

1. **Agent loop, not pipeline (+8).** Plan which behaviors matter, hypothesize a failure, design a probe, run it, observe, reflect, repair, retry, stop with a confidence.
2. **SIE as a substrate (+5).** Retrieval over past runs/code, rerank candidate probes, classify diffs, extract contracts from code and UI, guard approvals, vision-compare screenshots.
3. **Retrieval and rerank (+3).** Needs a real corpus: prior runs, repo code, logs. Without a corpus, retrieval is decorative.
4. **A new artifact (+5).** A reviewed, versioned **behavior contract** (or a **deletion receipt**) — not a test snapshot.
5. **Proof with a failure and a recovery (+3).** Show the agent wrong once, then correcting itself. Judges trust the loop more than a clean sweep.
6. **Scope freeze and live demo (+2).** Three cases, one measured number, one blocked action, one honest uncertainty.

## What the guidance changes

- **"Mock APIs are fine"** removes ErasureProof's only real weakness: the six data stores can be a SQLite DB, a JSON log, a cache directory, a backup zip, a CSV export, and an email outbox. Feasibility rises from 5 to 8.
- **"Focus on the agent"** penalizes every fixed pipeline in the list, including BehaviorLock as written.
- **"Use SIE meaningfully"** favors ideas where SIE does investigation, not decoration: ErasureProof (NER, embeddings, rerank, classification, OCR, guard) over DeadWeight (embeddings only).
- **"Originality matters"** penalizes snapshot/approval adjacency and rewards the deletion story, which has no incumbent in this event.

## Verdict

BehaviorLock can reach 87 with the six levers. ErasureProof reaches 92 because its agent must investigate, resolve identity, classify, extract, plan, guard, verify, and repair — and the mocks make it buildable. The ceiling is set by agent depth and SIE depth, not by domain breadth.
