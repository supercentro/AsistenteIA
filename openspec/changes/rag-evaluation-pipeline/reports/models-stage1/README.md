# models-stage1 (2026-12-30, revision 35ab40f)

Stage 1 of the judge model experiment (task 13.4), run once with the owner's authorisation: 33 requests of a cap of 50; ledger 730 authorised, 713 spent. Daily limits read by the owner: 500, 0 used, for each model (project TrabajoFinal, free tier). Not a measurement. Stored byte for byte; `SHA256SUMS` verifies it.

**Reading: `inconclusive`. Stage 2 is not run; no model is adopted.**

| | A `gemini-3.1-flash-lite` | B `gemini-3.5-flash-lite` |
|---|---|---|
| Attempts scored | 1 of 10 | 8 of 10 |
| Lost to the provider | 0 | 2 |
| Unusable output (technical) | 9 | 0 |
| Semantic breaches | 0 | 0 |
| `follow-02` | 1 scored, 4 cut at 4092 output tokens | 5 scored |
| `ans-hi04` | 5 empty statement lists | 3 scored, 2 lost |
| Requests | 11 | 22 |

The two lost attempts of B extracted their statements; their verdict requests got HTTP 503 (4 in all).

Verdicts do not decide in this stage. B rejected the statement that the context has no information on how the weights are adjusted in 3 of its 5 attempts on `follow-02`.

**Marking.** Sheet marked without model or score (`marks-proposed.json`), confirmed by the owner and saved as `marks.json` before the key was opened (`marks.sha256`), with no change. `s12` (arm A) adds "of an artificial neuron": not a new claim, the judge received the earlier turns that name it.
