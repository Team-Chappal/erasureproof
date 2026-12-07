# ErasureProof documentation

Start with the top-level [README](../README.md): what ErasureProof does, the results, and how to check them. The pages below go deeper, in the order most readers need them.

| # | Page | Read it to | Kind |
|---|---|---|---|
| 1 | [`sie.md`](sie.md) | see how each Superlinked SIE model is used: the five jobs, thresholds, code paths, the client, and how the ablation isolates SIE | how it works |
| 2 | [`architecture.md`](architecture.md) | follow one deletion request through the case state machine, the tool gate and the proof pipeline | how it works |
| 3 | [`walkthrough.md`](walkthrough.md) | see what the agent actually did in the published run, event by event, and what SIE handled | generated from `verified-run/`, never edited by hand |
| 4 | [`adapting.md`](adapting.md) | point ErasureProof at your own app: stores, the app adapter, the deletion call | guide |
| 5 | [`demo-script.md`](demo-script.md) | give the 3-minute demo, beat by beat, with the line to say at each | guide |
| 6 | [`reviews/`](reviews/README.md) | read the independent code review and how each finding was fixed and tested | record |
| 7 | [`design/`](design/README.md) | read the design set written before any code existed, and [what changed during the build](design/BUILT-VS-DESIGN.md) | historical: where it differs from the code, the code is current |

## Words used throughout

| Term | Meaning |
|---|---|
| **Store** | any place the app writes customer data: database, log, CSV export, email outbox, cache, backup, or a file dropped into the inbound folder |
| **P0 store** | a store that must be clean for a case to count as `erased`: the database, the app log, CSV exports, the email outbox, and any discovered file |
| **Survivor** | a record that still holds the customer after the app's own deletion has run |
| **Investigator** | the LLM role that traces a survivor to code, using only `search_code`, `read_file` and `cite_writer` |
| **Surgeon** | the LLM role that writes a regression test, then the patch |
| **Verifier** | plain Python, not a model: reverses each patch, reruns the tests and the app's suite, and replays a canary customer |
| **Receipt** | the typed, hash-anchored record of one case: what was deleted, what survived, what was fixed, what is retained, and what could not be verified |
| **Ablation** | the same pipeline run with and without the SIE layer, on the same data, to measure what SIE adds |
| **Verified run** | the published bundle in `verified-run/`, whose numbers `python -m erasureproof verify` recomputes offline |

## Regenerating the generated pages

- `docs/walkthrough.md`: `python -m erasureproof walkthrough`
- the numbers in the top-level README: `python -m erasureproof publish ...` for a new run, or `python -m erasureproof rescore` to re-derive them from the bundle already published
