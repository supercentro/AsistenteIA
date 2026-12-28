# comparison-1 (2026-12-27, revision d3c1110)

Format comparison of task 10.6: 30 requests (ledger 547 authorised, 527 spent), all HTTP 200. Not a measurement. Stored byte for byte; `SHA256SUMS` verifies it.

The sheet was marked before the key was opened; the owner confirmed the marks. Every answered or empty attempt split 5 and 5 per input, so the marker could guess that the split followed the format.

| | tools (function call) | schema (`responseSchema`) |
|---|---|---|
| Usable attempts | 0 of 10 | 10 of 10 |
| `follow-02` | 5 ended at the token limit (4092), no content | 5 scored 0.5 |
| `ans-hi04` | 5 empty statement lists | 5 scored 1.0 |
| Claims covered | none | 2 of 2 and 8 of 8 in every attempt |
| Wrong statements | none extracted | 0 |
| Requests, output tokens | 10, 20525 | 20, 4305 |
| Longest request | 48.6 s | 17.0 s |

Reading: **meets**. Not measured by its criteria: the verdicts. In `follow-02` the judge rejected the statement that the context has no information on how the weights are adjusted, in 5 of 5, pointing at a fragment about L2 regularisation; the one attempt of `diagnostic-1` that worked (function call) accepted it. Cause not established: the wording of the statements also differed.
