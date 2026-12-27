# Pilot run 2 (2026-12-27, revision d331c0f)

Evidence only: never a reference, a calibration input or a published result (decision N16), whole or
not for an engine. The owner saw its figures before approving the changes of group 9; those changes
come from completion failures and read no score.

| Attempt | Requests | Result |
|---|---|---|
| 1 | 21 | answers failed: `ReadTimeout` on `ans-hi04`, `ans-hi05` (19 obtained) |
| 2 | 26 | answers failed: `ReadTimeout` on `follow-02`, `trap-hist-01` (43 obtained) |
| 3 | 204 | complete (2 answers, 168 RAGAS, 34 DeepEval) |

| | RAGAS | DeepEval |
|---|---|---|
| Result | faithfulness 0.97 (28 of 29), relevancy 0.65, coverage 0.95 | correctness 0.98 (29 of 29) |
| State | not whole (`follow-02` faithfulness ended in `MAX_TOKENS` twice) | whole |

The root folder is the run directory after attempt 3; `attempt-1/` and `attempt-2/` keep what a later
attempt rewrote; `launch/` holds the launch scripts and logs. The scripts read the provider key from a
local `.env` at run time and hold none. `SHA256SUMS` lists every file. The figures are indicative
(TD-118, TD-121).
