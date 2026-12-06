# Provisional report: review of the sources cited in the stage B answers

Date: 2026-12-05. Change: `source-attribution-offline-evaluation`. Status: **SUPERSEDED on 2026-12-05 by `2026-12-05-final-report.md`** (the owner then provided their own decisions); what follows is the provisional state at the time, **PROVISIONAL, AI-assisted classification. The independent human validation is pending and has not been done.**

This report does not issue a verdict, does not change the E2 criterion or its historical verdicts (step_by_step FAIL, detailed FAIL, brief and with_examples inconclusive), and does not close TD-062, TD-087, decision Q8 or the evaluation.

## 1. Provenance of every label (read this first)

| Labels | Written by | Human? | Evidence |
|---|---|---|---|
| 283 real pairs and 72 controls, reviewer B | Six Claude subagents with a clean context, one per part of the packets, with the fixed prompt (SHA-256 `5764f06d...ced2e0`) | No | `labels-B.json` |
| 283 real pairs and 72 controls, reviewer A | Claude of the working session, after B, without opening B's label files | No | `labels-A.json` |
| 14 queue pairs and 35 sample pairs ("owner decisions") | **ChatGPT**, generated from the 49 pairs. **Not the owner and not an independent human review** | No | `chatgpt-decisions-original.json` (as received) and `ai-decisions-chatgpt.json` (same decisions plus `source`, so that the tool does not call them human) |
| 1 pair whose only marker is in a sources line (`baseline-repeat/ans-bd04/3`) | Deterministic rule, no reviewer | n/a | design D3.4 |

Consequences stated explicitly:
- The three sets of labels are produced by language models. Reviewers A and B belong to one model family; ChatGPT is a third, different model; it worked from the 49 pairs, and whether it saw the labels of A and B is not known.
- **The 0% disagreement of the sample is a cross-check by a third AI. It is not agreement between the models and the owner, and it is not a confirmation.** The tool now reports it as `ai_cross_check_agrees`, never as `confirmed`.
- Reviewer A had seen the aggregate label counts per part that B's subagents returned (not the labels per packet) before labelling, so A is only partly independent of B. B's isolation (read only the prompt and its part) is self-reported.

## 2. What was done and how it was checked

- Offline preparation on the six archived answer files (284 pairs; 283 reviewable): the retrieved blocks were rebuilt with the local embedder and checked per answer against the stored classification; two preparations gave identical packets (SHA-256 of `packets.txt` `165973eb...b646f7`). All 284 pairs are reproducible. The historical counts recomputed over the reproducible cases equal the stored ones: baseline 6, repeated baseline 4, step_by_step 7, brief 6, detailed 11, with_examples 5.
- 355 blind packets per reviewer (283 real, 72 controls: 24 positive, 24 easy negative, 24 hard negative). The owner approved the controls on 2026-12-05 and recorded the limitation that the positive controls are literal matches and the synthetic controls do not represent the whole complexity of real citations.
- Controls: reviewers A and B answered 72 of 72 correctly (0 errors in every kind, 0 ambiguous): both are reliable by the thresholds of the design.
- Coverage: 355 of 355 packets labelled by each reviewer, with no omission, duplicate or rejected entry.
- Agreement of A and B on the 283 real pairs: identical labels in 274 (96.8%); 9 differences (8 `supports_alone` against `ambiguous`, 1 `ambiguous` against `supports_jointly`); 5 pairs where both said `ambiguous`. 269 pairs are agreed, 14 went to the queue (ceiling 100).

## 3. Results (AI-assisted, provisional)

Categories after the queue and the sample were decided by ChatGPT (not by the owner):

| Category | Pairs |
|---|---|
| supports_alone | 242 |
| supports_jointly | 12 |
| no_claim | 22 (+1 deterministic, marker only in a sources line) |
| ambiguous | 7 |
| does_not_support | 0 |
| not reproducible / pending | 0 / 0 |

Pairs per run (all categories, 284 pairs): baseline 41, repeated baseline 40, step_by_step 45, brief 51, detailed 59, with_examples 48. Detail per run and group: `tool-report.md`.

Golden-set accepted flag against the category:

| | supports_alone | supports_jointly | no_claim | ambiguous |
|---|---|---|---|---|
| contains the accepted passage (199 pairs) | 196 | 1 | 0 | 2 |
| does not contain it (58 pairs) | 33 | 8 | 12 | 5 |
| no expected passage (26 pairs) | 13 | 3 | 10 | 0 |

The 58 pairs without the accepted passage, per run (the reading that the historical metric could not make):

| Run | Pairs | supports_alone | supports_jointly | no_claim | ambiguous | does_not_support |
|---|---|---|---|---|---|---|
| baseline | 6 | 5 | 0 | 0 | 1 | 0 |
| baseline-repeat | 4 | 3 | 0 | 0 | 1 | 0 |
| step_by_step | 8 | 7 | 0 | 0 | 1 | 0 |
| brief | 11 | 2 | 1 | 7 | 1 | 0 |
| detailed | 23 | 10 | 7 | 5 | 1 | 0 |
| with_examples | 6 | 6 | 0 | 0 | 0 | 0 |

Descriptive observations (not causal claims and not a verdict):
- No real pair was labelled `does_not_support` by either reviewer or by the third AI. In 33 of the 58 pairs outside the accepted passage the block supports the attached statements on its own, and in 8 more only together with the other blocks of the same marker.
- 12 of those 58 pairs are markers on statements that assert nothing about the content (for example a refusal that carries `[1, 2, 3, 4, 5]`), 7 in brief and 5 in detailed; they were counted as "cited without an accepted passage" by the historical metric.
- The pairs of detailed outside the accepted passage (23) are more numerous than those of the baselines (6 and 4); the review says what those extra pairs are, not whether the longer answers are better.

## 4. Limitations

- Everything above is model-labelled: the three labelling sources are language models, two of one family, and the third may have seen the others' labels. There is no human validation.
- The review judges the statements attached to a rank against the text of the block; it does not judge the faithfulness of the whole answer, the pedagogical quality or retrieval. The retrieval of follow-ups (option B) is outside this review.
- The golden set is fictitious and provisional, accepts one passage per case, and there is one run per option; the counts are not statistical tests.
- Blindness holds for the golden-set verdict and the mapping, not for the style and length of the answers.
- The controls are shorter and easier than real items; the positives are literal matches.
- The `source` of a decision file is self-declared: the tool treats only the exact value `owner` as human and cannot tell an AI file from a human one, so the process (not the tool) guarantees the human validation.
- The unit is the pair of an answer and a rank; one pair outside the review has no statement (`baseline-repeat/ans-bd04/3`).

## 5. Pending controls (the evaluation is not complete)

1. **Task 3.4, independent human validation:** the owner has to decide the 14 queue pairs and judge the 35 sample pairs (page `owner-review.html`, kept outside the repository with the packets). Until then no category is confirmed or not confirmed by a human. This task stays open.
2. Final report (task 4.1) with the human decisions, and independent review of that final report (task 4.2).
3. Documentation (task 7.1: TD-062, TD-087, roadmap) only with the owner's approval after 1 and 2; nothing was edited.
4. Archive only after the owner's decision (task 7.3).

## 6. Recommendation

- **GO** to keep this report as provisional evidence and to run the human validation of the 49 pairs.
- **NO-GO** to close the evaluation, to update TD-062 or TD-087, to reinterpret E2 or to cite the 0% disagreement as human confirmation. The workflow requires the owner's real review (task 3.4) before the final report.

## 7. Files and digests (first 16 hex of SHA-256)

| File | SHA-256 (of the file as versioned: LF line endings) |
|---|---|
| `labels-A.json` | `494ff6ff2b2a9d2c` |
| `labels-B.json` | `5d72dc516557c516` |
| `chatgpt-decisions-original.json` | `1bcd7082763037b3` |
| `ai-decisions-chatgpt.json` | `7c6213f24da892c5` |
| `prepare-report.json` | `5dca89f8f20a90a9` |
| `tool-report.json` | `d50c08c9e2b8add9` |
| `tool-report.md` | `2a252d9ef93d648f` |
| reviewer prompt `../../reviewer-prompt.md` | `5764f06d2ec8498174f078b1188389ee858fc114dff9f960dd645c825aced2e0` |

Packets, the private mapping, the controls for the owner and the page for the human review are outside the repository.
