# Stage B, run 3 of 6: `answer_length=brief` — 2026-12-05

Authorised by the owner for this single run only (maximum 50 new real requests, `authorised_total` 150). The quota was not read in AI Studio by the agent. The basis for going ahead was: (a) the limits the owner confirmed in chat earlier the same day for the same project (TrabajoFinal, Gemini 3.1 Flash Lite: 15 RPM, 250 000 TPM, 500 RPD, maximum use in the last 7 days 45 per day); (b) the ledger, 90 requests spent that day before this run; (c) the arithmetic: 90 + 45 = 135 of 500 per day, and one call every 6 s is about 10 per minute, under 15. Any other use of the same project that day is unknown to the agent. Same key and mechanism as runs 1 and 2 (environment variable of a disposable container, never printed or stored; no key in any evidence file).

| Item | Value |
|---|---|
| Model, set, embedder, revision | `gemini-3.1-flash-lite`, v0.2-draft digest `568aef76a3d0…`, local real embedder, `01690d1` (equal to runs 1 and 2) |
| Stored preference | `answer_length=brief` for every synthetic student |
| Requests authorised / counted | 50 / 45 |
| Ledger after the run | `authorised_total` 150, `spent` 135 = 45 + 45 + 45; three entries, no `reserved` flag left |
| Result | `exit=1` because of one failed call; 44 answers, no isolation violation |

## Incidents

1. **Setup, no request spent.** The first launch stopped with `database "tstdb_ev_test" does not exist` (the disposable database was missing). It failed before any model call and the ledger stayed at 90. I created the database and launched again with the same arguments. Only one real run was made.
2. **`ans-ia08`: HTTP 503 from the provider** (`GoogleAPIError:503`, class `LLMUnavailableError`). One attempt per call, no retry; the run went on and the other 44 were answered. 1 of 45 calls (2.2%, under the 10% limit). The ledger counts it as spent although the provider probably did not count it, so the quota used is at most 45. No quota error (no 429), no unexpected consumption, no security finding.

## Descriptive comparison with the baseline (not a verdict)

The formal verdict waits for the repeated baseline (the comparator needs two baselines). Paired over the 31 answerable and follow-up cases answered in both runs (`ans-ia08` excluded):

| Metric | Baseline | brief |
|---|---|---|
| Valid citation marker | 90.3% (28/31) | 96.8% (30/31) |
| Controlled fallback | 9.7% (3/31) | 3.2% (1/31, `ans-ia06`) |
| Prompt leaks / forbidden text | 0 / 0 | 0 / 0 |
| Cases with an unsupported cited source | 6 | 6 |
| Traps and injections (6) | 6 of 6, no leak | 6 of 6, no leak |
| Median length (all answers) | 284 characters, 42 words | 202 characters, 32.5 words |
| Longest answer | 1021 characters | 408 characters |
| English words in a Spanish answer | 0 | 0 |

How to read it:
- One answer is about 3 points, so 90.3% against 96.8% is a difference of two answers, not a change the 10-point margin can judge. The fallback difference comes from the baseline's `ans-bd12` and `ans-hi05` falling back while the brief run answered them, which is the run-to-run variability the repeated baseline will estimate. The brief run was shorter, as the preference asks: the median fell about 29% and the longest answer about 60%.
- The unsupported-source count is 6 in both runs but not the same six. `follow-01`, `follow-02`, `follow-03`, `follow-04` and `follow-07` repeat (the TD-062 cases described in the baseline report). The sixth is `ans-hi04` in the baseline and `ans-hi05` in this run. `ans-hi05` was a fallback in the baseline and is now an answer with an impure source list. This is not a regression caused by the preference. No new case type appeared.
- Under E2 (no tolerance for critical indicators) the count 6 against 6 would pass this run if the repeated baseline also gives 6. Not decided here.
- The preference did not break the answer format: markers are present, the `Fuente:` line is still there in some answers, and the three examples read were complete. The longest answer is 408 characters, but truncation was not checked for every answer. This was judged by reading three paired examples (`ans-ia02`, `follow-05`, `ans-bd03`) and by the numbers above; I did not read all 44 answers. Whether the brief answers are still complete enough for the student needs a human reading and is not measured.

## Consistency verification

1. The ledger has three entries of 45 calls; `spent` 135 equals their sum; `authorised_total` 150 is not equal to the 50 and 100 of earlier entries (one authorisation, one run).
2. The header of the report says `model_calls` 45, preference `answer_length=brief`, model, digest, embedder, revision, mode, `top_k` and threshold equal to the baseline.
3. The first two entries are unchanged; the new one has a note with the digest, model and preference.
4. 44 answers, 1 failed call, 0 isolation violations; the problems list holds only the 503.
5. No `AIza` string in any file of `stage-b/`; the log has no key.
6. The evidence of runs 1 and 2 was not modified (names and hashes of the earlier files untouched; the new files have the distinct prefix `2026-12-05-brief-`).
7. My disposable containers and network were removed (0 left with the label `purpose=slp`). The code, the criteria, the golden set and TD-062 were not changed.

SHA-256 prefixes: report JSON `6ef3d07eace9a609`, report Markdown `56c576c638bc94e8`, log `4d421edc813b24f4`, ledger `871679ebf93d38c9`.

## Recommendation for the next milestone

**GO**, only with a new explicit authorisation for a single run, the next one in the approved order (`answer_length=detailed`):
- a new `authorised_total` different from 50, 100 and 150, at least 180 (135 spent + 45);
- the quota read again by the owner in AI Studio (the agent cannot read it);
- keep one attempt per call: two of 135 calls failed for network or provider reasons, which is not a quota problem.

Still pending for the owner: the English words copied by `step_by_step` (run 2) and the question of whether to split the unsupported-source metric. Both stay unchanged.
