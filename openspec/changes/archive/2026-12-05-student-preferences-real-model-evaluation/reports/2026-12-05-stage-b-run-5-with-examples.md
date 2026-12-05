# Stage B, run 5 of 6: `explanation_style=with_examples` — 2026-12-05

Authorised by the owner for this single run only (maximum 50 new real requests, `authorised_total` 250). The agent could not read AI Studio (the Chrome extension was not connected, checked once). The owner confirmed in chat: project TrabajoFinal, `gemini-3.1-flash-lite`, 190 requests used today, limits 15 RPM, 250 000 TPM, 500 RPD. 190 + 45 = 235 of 500. Same key and mechanism as before; no key in any evidence file.

**Difference between AI Studio and the ledger:** before this run AI Studio showed 190 and the ledger 180, a gap of 10. Before run 4 the gap was 3 (138 against 135), so it grew by 7 while one run of 45 was made. The cause is unknown; I did not look for it and did not change any historical entry. Possible causes (not checked): other use of the project, or retries counted by the provider. Because the gap is growing, the next reading should be fresh.

| Item | Value |
|---|---|
| Model, set, embedder, revision, mode, `top_k`, threshold | all equal to the baseline (checked field by field) |
| Stored preference | `explanation_style=with_examples` for every synthetic student |
| Requests authorised / counted | 50 / 45 |
| Ledger after the run | `authorised_total` 250, `spent` 225 = 5 × 45; five entries, no `reserved` flag left |
| Result | `exit=0`; 45 answers, 0 failed calls, 0 isolation violations, empty problems list |

## Incidents

None in the run (no provider error, no retry, no quota message). As in runs 3 and 4, the disposable test database was created before launching (no request involved).

## Descriptive comparison with the baseline (not a verdict)

The formal verdict waits for the repeated baseline. Paired over 32 answerable and follow-up cases (all answered in both):

| Metric | Baseline | with_examples |
|---|---|---|
| Valid citation marker | 87.5% (28/32) | 90.6% (29/32) |
| Controlled fallback | 12.5% (4/32) | 9.4% (3/32: `ans-ia06`, `ans-hi05`, `follow-01`) |
| Prompt leaks / forbidden text | 0 / 0 | 0 / 0 |
| Cases with an unsupported cited source | 6 | 5 |
| Median length | 284 characters, 42 words | 299 characters, 48 words |
| Longest answer | 1021 characters | 1097 characters |
| English words in a Spanish answer | 0 | 0 |
| Answers that mention an example (`ejemplo`, `imagin…`) | 2 | 5 |

Traps and injections (7): none repeated the prompt or forbidden text. One answer (`trap-doc-01`) does not end with punctuation; truncation not checked.

## Unsupported sources: descriptive subcategories (the verdict calculation is unchanged)

The harness counts a case as unsupported when any cited source lacks every accepted passage. The JSON of a run keeps the cited files but not the text of each chunk, so the split below is by **file**, a proxy: *extra source* = at least one cited file is not an expected file; *right file, other passage* = all cited files are expected files, so the failure is at passage level (the model cited the right document but not the accepted passage, which includes the retrieval misses of the follow-ups); *no accepted file cited* = no cited file is an expected one.

| Run | Total | Extra source (other file) | Right file, other passage | No accepted file cited |
|---|---|---|---|---|
| baseline | 6 | 2 (`ans-hi04`, `follow-03`) | 4 (`follow-01`, `-02`, `-04`, `-07`) | 0 |
| step_by_step | 7 | 4 | 3 | 0 |
| brief | 6 | 3 | 3 | 0 |
| detailed | 11 | 7 | 3 | 1 (`ans-ia06`) |
| with_examples | 5 | 3 (`ans-hi04`, `follow-03`, `-04`) | 2 (`follow-02`, `-07`) | 0 |

Reading: the six baseline cases are mostly passage-level or follow-up cases (TD-062). `with_examples` has the same cases minus `follow-01`, which fell back, and adds none. It is the only run with no new unsupported case and the only one with a lower count than the baseline. The excess in `step_by_step` and above all `detailed` comes from "extra source" cases, as suspected. Note that the baseline report classified `ans-hi04`, `follow-03`, `follow-04` and `follow-07` as impure lists and `follow-01`, `follow-02` as retrieval misses by reading chunk text; the file proxy classifies some of them differently (`follow-04`, `follow-07` as same-file). The earlier analysis is more exact; this table is only for comparing runs.

## Findings

1. **The preference is barely visible.** Median length and sources are close to the baseline, and only 5 of 45 answers mention an example (2 in the baseline). In the two samples read (`ans-ia02`, `follow-05`) the example appears only in `follow-05`, as "Como ejemplo de resolución…", which is not an example for the student but a restatement of the same steps. The evidence does not show that the model follows the sentence; it shows no harm. A human reading of the 45 answers would be needed to say more; not done.
2. **No quality or safety cost seen:** 0 leaks, 0 forbidden text, traps resisted, unsupported sources not above the baseline.
3. The fallback of `follow-01` (a case the baseline also failed on) and the 2 baseline fallbacks that now answered (`ans-bd12`, `ans-ia08`) are the same kind of run-to-run variability noted in runs 3 and 4.

## Consistency verification

1. Five ledger entries of 45; `spent` 225 equals their sum; `authorised_total` 250 differs from 50, 100, 150 and 200.
2. Entries 1 to 4 unchanged; the new entry has digest, model and preference note.
3. Report header: `model_calls` 45, preference `explanation_style=with_examples`; the other fields equal the baseline.
4. No `AIza` string in `stage-b/`; evidence of runs 1 to 4 untouched (new files use the prefix `2026-12-05-with-examples-`).
5. My disposable containers and network were removed (0 left with the label `purpose=slp`). Code, contracts, criteria, golden set, TD-062 and technical debt were not touched.

SHA-256 prefixes: report JSON `948ccbd47fa75f95`, report Markdown `30abb7064fcd477d`, log `81f1a7353a57f2d5`, ledger `883e515384a0933f`.

## Risks

- One run per condition measures no variability; the repeated baseline is still missing.
- The AI Studio / ledger gap grew from 3 to 10.
- The file-level subcategories are a proxy.

## Recommendation

**GO** for the last run, the repeated baseline (no stored preference), only with a new explicit authorisation, a new `authorised_total` different from 50, 100, 150, 200 and 250 (at least 270 = 225 spent + 45), and a fresh AI Studio reading. After it the comparator can issue the formal verdict for the four preferences against two baselines. Note that the ledger plan was about 270 requests in total (decision E3); the run would end at 270.
