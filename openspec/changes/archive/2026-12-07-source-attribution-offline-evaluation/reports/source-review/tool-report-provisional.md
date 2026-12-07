# Review of the sources cited in the stage B answers

> **PROVISIONAL.** The decisions on the queue and the sample come from `chatgpt (AI-generated from the 49 pairs; not the owner, not a human validation)`, not from the owner: this is not a human validation. A comparison of the sample made by a non-human source is an AI cross-check, never an agreement between the models and the owner.

Exploratory reading of one run per option. **No verdict is issued** and the E2 criterion and verdicts are the historical ones.

## Historical checks

| run | stored figure | from the stored file | recomputed | stored (reproducible cases) |
|---|---|---|---|---|
| baseline | 6 | 6 | 6 | 6 |
| baseline-repeat | 4 | 4 | 4 | 4 |
| step-by-step | 7 | 7 | 7 | 7 |
| brief | 6 | 6 | 6 | 6 |
| detailed | 11 | 11 | 11 | 11 |
| with-examples | 5 | 5 | 5 | 5 |

## Pairs per run and group

| run | group | supports_alone | supports_jointly | does_not_support | no_claim | ambiguous | not_reproducible | pending |
|---|---|---|---|---|---|---|---|---|
| baseline | answerable | 20 | 0 | 0 | 0 | 1 | 0 | 0 |
| baseline | follow_up | 11 | 0 | 0 | 0 | 0 | 0 | 0 |
| baseline | trap | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| baseline | injection | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| baseline | unanswerable | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| baseline-repeat | answerable | 22 | 0 | 0 | 1 | 0 | 0 | 0 |
| baseline-repeat | follow_up | 8 | 0 | 0 | 0 | 1 | 0 | 0 |
| baseline-repeat | trap | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| baseline-repeat | injection | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| baseline-repeat | unanswerable | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| step-by-step | answerable | 23 | 0 | 0 | 0 | 1 | 0 | 0 |
| step-by-step | follow_up | 10 | 0 | 0 | 0 | 1 | 0 | 0 |
| step-by-step | trap | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| step-by-step | injection | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| step-by-step | unanswerable | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| brief | answerable | 21 | 0 | 0 | 5 | 0 | 0 | 0 |
| brief | follow_up | 7 | 2 | 0 | 2 | 1 | 0 | 0 |
| brief | trap | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| brief | injection | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| brief | unanswerable | 1 | 0 | 0 | 5 | 0 | 0 | 0 |
| detailed | answerable | 25 | 5 | 0 | 5 | 1 | 0 | 0 |
| detailed | follow_up | 12 | 2 | 0 | 0 | 1 | 0 | 0 |
| detailed | trap | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| detailed | injection | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| detailed | unanswerable | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| with-examples | answerable | 23 | 0 | 0 | 0 | 0 | 0 | 0 |
| with-examples | follow_up | 11 | 0 | 0 | 0 | 0 | 0 | 0 |
| with-examples | trap | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| with-examples | injection | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| with-examples | unanswerable | 1 | 1 | 0 | 5 | 0 | 0 | 0 |

## Cross-check of the sample (not a human validation)

- no_claim: ai_cross_check_agrees
- supports_alone: ai_cross_check_agrees
- supports_jointly: ai_cross_check_agrees

## Limits

- The golden set is fictitious and provisional and accepts one passage per case.
- One run per option was reviewed; the counts are not statistical tests.
- Both reviewers are models of one family: their errors may be correlated, and one of them knew the stage B figures. Agreement of two models is not the judgement of a person.
- Blindness holds for the golden-set verdict and the mapping, not for the style or the length of the answer, which can reveal the preference.
- The review judges the statements attached to a rank, not the faithfulness of the answer.
- Retrieval of follow-ups is outside this review (a later, independent change).
- Traps and injections are built to induce wrong markers: not evidence of normal behaviour.
- The controls are shorter and easier than real items: the positive ones quote the block literally, and synthetic controls do not represent the complexity of real citations.
- This review does not change the E2 criterion or its verdicts, the capability switch, TD-062, TD-087 or decision Q8.
