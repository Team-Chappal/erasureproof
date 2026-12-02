# Council scoring guide (round 2)

You are a judge. Your job is not to encourage anyone. Half of these ideas must die. Read `research/COUNCIL-BRIEF.md` first for the rubric and constraints; this file tells you how to score and what to return.

## The 100-point scorecard

Score each criterion independently. Use the anchors, not vibes.

| Criterion | Pts | 90–100% (top band) | 50–80% (middle) | 0–40% (bottom) |
|---|---|---|---|---|
| **Use-case relevance** | 25 | The problem *is* the inference layer: routing, cost, latency, reliability, governance, safety, agent control, debugging. Remove SIE and the product cannot exist. | Real work done by SIE, but the product would survive with one generic API. | SIE is plumbing (embeddings in a RAG loop). |
| **Originality** | 15 | Nothing like it among ~234 submissions; named prior art is adjacent but structurally different; the delta is a sentence. | A known pattern applied to a new domain. | Stale-answer checker, agent arena, token-saving coding agent, another RAG bot, another PR reviewer. |
| **Integration depth** | 25 | Multiple SIE primitives doing distinct load-bearing work; ships a plugin/recipe/MCP tool/upstream contribution; calls actually traverse SIE. | Calls SIE, uses 2–3 primitives, no contribution back. | One endpoint wrapped. |
| **Problem-statement fit** | 5 | Unmistakably Track 2: real job, tools/MCP, checks its own work, measured number, safety gate. | Partially. | Reads like Track 1. |
| **Code substance** | 10 | Thousands of LOC, many modules, real architecture. | A few hundred LOC. | One script/notebook. |
| **Engineering quality** | 10 | Tests, CI, Dockerfile, `.env.example`, LICENSE, deterministic `make verify`. | Some of those. | None. |
| **Documentation** | 5 | Four required lines at the top + explains SIE usage precisely. | Generic README. | Thin. |
| **Development activity** | 5 | New repo, commits spread over ≥4 days, several contributors. | New repo, one burst. | Pre-existing repo (also −3). |

Penalties to flag: committed real key (−5), repo predates the hackathon (−3), `.env`/deps committed (−2 each).

## The five hard questions (any "no" caps the idea at 70 total)

1. **The subtraction test** — delete SIE from the diagram. Does the product still work? If yes, relevance ≤ 12/25 and the idea cannot win.
2. **The prior-art test** — name the closest existing project. If it already does this at >1k stars, originality ≤ 8/15 unless the delta is mechanical and provable.
3. **The proof test** — is there a number that can be computed in 5 days on hardware we have (Windows, no Docker, no kubectl)? "We will evaluate it" is not a number.
4. **The never-done test** — would a judge who has seen 234 submissions say "I have not seen this"? If it is a known category with a twist, say so.
5. **The breadth test** — does it solve a field or a gap? One sentence: "this matters to N kinds of teams because…"

## Return format (per idea, then a ranking)

```
### <Idea name> — <TOTAL>/100
relevance 22/25 · originality 11/15 · depth 20/25 · fit 5/5 · code 7/10 · eng 6/10 · docs 4/5 · activity 4/5
WHAT IT IS: one sentence.
KILL REASON: the single strongest reason this loses. (Or "does not die".)
WHAT WOULD MAKE IT WIN: the one change that adds the most points.
UNIQUENESS VERDICT: never-seen / known-with-a-twist / common.
FIVE-DAY VERDICT: buildable / risky / impossible on our hardware.
```

Then:
```
## Ranking
1. <name> — <total> — <why it beats #2, one clause>
...
## Merge proposals
<two or three ideas that should be combined, and what the union would score>
## Ideas to kill outright
<names + one-line reason each>
```

## Scoring discipline

- Do not give two ideas the same total. Force rank order.
- If an idea's score depends on a resource we lack (Docker, kubectl, GPU, a dataset that does not exist), mark it and deduct in "five-day verdict".
- Reward ideas that produce a **negative or surprising number** (a measured failure rate, a detected regression). Judges remember those.
- Punish anything whose demo is a dashboard, a chatbot, or a leaderboard.
- Be specific about prior art: name and URL, never "there are some projects".
