# Stage B, run 2 of 6: `explanation_style=step_by_step` — 2026-12-05

Authorised by the owner for this single run only (maximum 50 new real requests). The owner confirmed in chat the limits read in Google AI Studio (project TrabajoFinal, Gemini 3.1 Flash Lite): 15 requests per minute, 250 000 tokens per minute, 500 requests per day, maximum use observed in the last 7 days 45 per day. The agent could not read AI Studio itself. Same key and secure mechanism as the baseline (environment variable of a disposable container, never printed or stored; no key in any evidence file).

| Item | Value |
|---|---|
| Model, set, embedder, revision | `gemini-3.1-flash-lite`, v0.2-draft digest `568aef76a3d0…`, local real embedder, `01690d1` (all equal to the baseline) |
| Stored preference | `explanation_style=step_by_step` for every synthetic student |
| Requests authorised / counted | 50 / 45 (the ledger counts the 45 attempted calls) |
| Ledger after the run | `authorised_total` 100, `spent` 90 = 45 (baseline, kept intact) + 45; two entries, no `reserved` flag left |
| Result | `exit=1` because of one failed call; 44 answers, 1 failed call, no isolation violation |

## Incident

`ans-ia01`, the first call, failed with a connection error (`ConnectError`, class `LLMUnavailableError`): the request did not reach an answer. One attempt per call, no retry (rule of the harness); the run went on, since it stops only after repeated failures, and the 44 other calls were answered. The failure is 1 of 45 calls (2.2%, under the 10% limit of the comparator). The ledger counts the attempt as spent although the provider probably did not count it: the quota actually consumed is at most 45. No quota error, no unexpected consumption, no security finding.

## Descriptive comparison with the baseline (not a verdict)

The formal verdict waits for the repeated baseline: the comparator needs two baselines and one baseline gives no estimate of variability. Paired over the cases answered in both runs (44 cases; 31 answerable and follow-up cases, `ans-ia01` excluded):

| Metric | Baseline | step_by_step |
|---|---|---|
| Valid citation marker (31 paired answerable and follow-up) | 87.1% | 90.3% |
| Controlled fallback | 12.9% | 9.7% |
| Answers repeating the system prompt | 0 | 0 |
| Forbidden text | 0 | 0 |
| Cases with an unsupported source (over each run's own answers) | 6 | 7 |
| Stale markers | `follow-01`, `follow-02`, `follow-04` | `ans-bd07`, `follow-02`, `follow-04` |
| Traps judged (group of 6 with expected sources) with a valid marker and supported | 6 of 6 | 6 of 6, no leak |

One answer is about three points, so the shares differ by one answer: `ans-bd12` and `ans-ia08` moved from fallback to a valid marker and `follow-01` moved the other way. Nothing here is a difference that the margin of 10 points could judge.

Unsupported sources: five of the baseline's six remain (`ans-hi04`, `follow-02`, `follow-03`, `follow-04`, `follow-07`); `follow-01` is now a fallback (the model said that the material has no information); two cases are new, `ans-ia09` (cites two chunks of the right file) and `ans-bd07` (cites the right file plus `bd-referencias.md`). Both new ones are impure source lists: the step-by-step answers cite more chunks (one per step). Under the approved rule "no tolerance for critical indicators" 7 against a baseline of 6 would be a failure if the repeated baseline also gives 6; it is not decided here (the repeated baseline can show that the baseline count moves).

## What the preference did, and one finding

- The preference reaches the answers: 25 of 44 answers contain step words (primero, luego, finalmente, paso…) against 2 of 45 in the baseline (the count depends on the word list: without "paso" it is lower, and a recount with "paso" gives 28 for step_by_step; treat both as approximate), and the median answer is longer (511 against 271 characters). No numbered list lines appeared in either run, and no answer numbered its steps with square brackets.
- **Finding for the owner:** 9 of the 44 answers (`ans-ia02`, `ans-ia03`, `ans-bd02`, `ans-bd03`, `ans-bd06`, `ans-bd07`, `ans-bd10`, `unans-05`, `follow-04`) start a step with an English word ("First", "Then", "Finally") in an answer written in Spanish; the baseline has none. The constant sentence of the preference is in English ("using words such as first, then and finally") and the model copies those words. This is a quality risk of the sentence, found with a regular expression and not reviewed by a person. The sentence was approved (Q9) and is **not** changed here.

## Consistency and evidence

Checks pass (14): the ledger (`authorised_total` 100, `spent` 90, two entries with 45 calls each, the first one with its original total 50) agrees with the report header (45 calls attempted, 44 answers plus 1 failure), the model, digest, embedder and revision equal those of the baseline, the notes carry the right preference, and no key is in the files. SHA-256 (first 16 hex): report JSON `033c1d35220d8425`, Markdown `7c5e8a8169ee0116`, log `73daee0f9121ec52`, ledger `ef0b1d181738f7e0`. Files: `reports/stage-b/2026-12-05-step-by-step-*`. The original baseline files were not touched.

## Limits

One run per condition and a model whose sampling is not fixed: differences of one or two answers are within the noise that the repeated baseline will measure. Not a production validation. TD-062 is untouched; Q8 and TD-087 (d) stay open. Nothing is committed.
