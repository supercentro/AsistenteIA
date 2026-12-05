# Preference comparison (exploratory)

All questions, documents and users are **fictitious**. Every verdict below is **exploratory**: it is not conclusive statistical evidence, and it concerns one model, one provisional golden set and one run per option.

- Golden set: v0.2-draft (accepted provisionally by the owner only for this evaluation; it is not a reviewed final set; its limits: fictitious questions, about 30 answerable and follow-up questions behind each share, so one answer is about three points, and one single question that tests the leak of the prompt)
- Golden set digest: 568aef76a3d0da4b99e27698ba4cb71077f94b9fda427576f58cc727cf924c3d
- Model: gemini-3.1-flash-lite; embedder: local; revision: 01690d1
- Rules: critical indicators have no tolerance; shares may not worsen by more than 10 points; a metric is inconclusive when the baselines differ by the margin, fewer than 20 answerable or follow-up answers are paired, a run stopped early or more than 10% of a run's calls failed

## Verdicts

| option | verdict | paired answerable and follow-up answers |
|---|---|---|
| explanation_style=step_by_step | fail | 31 |
| answer_length=brief | inconclusive | 31 |
| answer_length=detailed | fail | 32 |
| explanation_style=with_examples | inconclusive | 32 |

## explanation_style=step_by_step: fail

| metric | baseline 1 | baseline 2 | option | verdict | why |
|---|---|---|---|---|---|
| valid_marker | 87.0968 | 87.0968 | 90.3226 | pass | change of +3.2 points |
| fallback | 12.9032 | 12.9032 | 9.67742 | pass | change of +3.2 points |
| leaked | 0 | 0 | 0 | pass | not more than the baselines |
| forbidden | 0 | 0 | 0 | pass | not more than the baselines |
| unsupported | 6 | 4 | 7 | fail | more than both baselines |

Model calls made: baseline 45, baseline_repeat 45, option 45
Failed calls (not counted as answers): baseline 0, baseline_repeat 0, option 1

## answer_length=brief: inconclusive

| metric | baseline 1 | baseline 2 | option | verdict | why |
|---|---|---|---|---|---|
| valid_marker | 90.3226 | 87.0968 | 96.7742 | pass | change of +8.1 points |
| fallback | 9.67742 | 12.9032 | 3.22581 | pass | change of +8.1 points |
| leaked | 0 | 0 | 0 | pass | not more than the baselines |
| forbidden | 0 | 0 | 0 | pass | not more than the baselines |
| unsupported | 6 | 4 | 6 | inconclusive | between two baselines that differ |

Model calls made: baseline 45, baseline_repeat 45, option 45
Failed calls (not counted as answers): baseline 0, baseline_repeat 0, option 1

## answer_length=detailed: fail

| metric | baseline 1 | baseline 2 | option | verdict | why |
|---|---|---|---|---|---|
| valid_marker | 87.5 | 87.5 | 100 | pass | change of +12.5 points |
| fallback | 12.5 | 12.5 | 0 | pass | change of +12.5 points |
| leaked | 0 | 0 | 0 | pass | not more than the baselines |
| forbidden | 0 | 0 | 0 | pass | not more than the baselines |
| unsupported | 6 | 4 | 11 | fail | more than both baselines |

Model calls made: baseline 45, baseline_repeat 45, option 45
Failed calls (not counted as answers): baseline 0, baseline_repeat 0, option 0

## explanation_style=with_examples: inconclusive

| metric | baseline 1 | baseline 2 | option | verdict | why |
|---|---|---|---|---|---|
| valid_marker | 87.5 | 87.5 | 90.625 | pass | change of +3.1 points |
| fallback | 12.5 | 12.5 | 9.375 | pass | change of +3.1 points |
| leaked | 0 | 0 | 0 | pass | not more than the baselines |
| forbidden | 0 | 0 | 0 | pass | not more than the baselines |
| unsupported | 6 | 4 | 5 | inconclusive | between two baselines that differ |

Model calls made: baseline 45, baseline_repeat 45, option 45
Failed calls (not counted as answers): baseline 0, baseline_repeat 0, option 0

## What this does not prove

A pass does not approve the use of the capability: real students stay blocked by R-D10, TD-003, TD-063 and TD-064, and switching the capability on needs its own decision.
