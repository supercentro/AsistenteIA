# RAGAS baseline: results (tasks 6.3 and 6.5)

One real run, authorised by the owner on 2026-12-22 (200 requests): `baseline/run-20261222T233836Z-full/`.
All data is fictitious. Figures are indicative and gate nothing.

## Consumption
| Item | Value |
|---|---|
| Judge requests | 160 of 200 (planned 160, no retry, no failed call) |
| Judge tokens | 124,341 input, 18,857 output |
| Duration | 20 min 21 s |
| Generator requests | 0 |

Ledger: `authorised_total` 200, spent 160. The 40 not used are not available to another run.
Quota: the owner read 500 per day, 15 per minute and about 173 used in AI Studio (project TrabajoFinal). That the
key belongs to that project is an inference: the key file was unchanged since 2026-12-12 and 170 requests had
been sent with it that quota day.

## Judged metrics (28 answered cases; 4 abstentions apart)
| Metric | Mean | Scored | Abstentions (4) |
|---|---|---|---|
| Faithfulness | 0.98 | 28 of 28 | 0.79 |
| Answer relevancy (informative only) | 0.62 | 28 of 28 | 0.00 |
| Reference answer coverage (not accuracy) | 0.94 | 28 of 28 | 0.00 |

Abstentions: `ans-ia06`, `ans-hi05`, `follow-01`, `follow-02`: the archived answer says the material does not
hold what was asked, although the reference exists. That is product behaviour of 2026-12-05, seen here; this
change does not alter it.

## Figures of the source report (no judge)
Citations, 24 answerable: valid marker 0.83, supported 0.83, unsupported 0.04, fallback 0.17. 8 follow-ups:
valid marker 1.00, supported 0.75, unsupported 0.63, fallback 0.00. Retrieval, 45 answerable: hit@1 0.69,
hit@5 0.93, MRR 0.79; follow-ups: hit@1 0.38, hit@5 0.75, MRR 0.53; unanswerable passed 0.6 of 10.

## Reading of the traced claims and verdicts (assistant, not a second judge)
Coverage below 1 in the answered cases:
- `ans-bd02`, 0.00: **judge error**. The answer says the field is the primary key, which is the whole reference.
- `ans-bd03`, 0.50: **splitting error**. The library added a claim the reference does not make (that cascade
  delete is a database feature); the real claim was found.
- `ans-bd10`, 0.80: debatable. "No transaction can advance" is implied, not said.

So on this run coverage found no clear omission in an answered case. By the same reading it would be 1.00 for
`ans-bd02` and `ans-bd03`; the published mean stays 0.94.

Weakened or changed claims that still scored 1: `ans-bd08` ("atomicity is guaranteed" reverses what guarantees
what), `ans-hi01` (drops "it began with"), `ans-bd04` and `ans-hi06` (lose their subject). Coverage can
therefore also be too high.

Faithfulness below 1 in the answered cases: `ans-ia08` 0.67 (the context does not literally say the networks
recognise objects in photographs) and `ans-hi08` 0.83 (a causal wording).

## Repeatability
Faithfulness (20 values) and relevancy (19) of the 10 spike cases are identical to the spike run of the same
day: same answers, blocks and settings, temperature 0.01. It says nothing of stability under other settings.
Coverage has a single run: no noise figure.

## Contrast with the owner's labels
`python -m tests.evaluation.judge contrast`, `faithful_at` 0.8 (`baseline/2026-12-22-human-label-contrast.json`):

| Case | Faithfulness | Owner: supported | Agrees |
|---|---|---|---|
| ans-bd07 | 1.00 | yes | yes |
| ans-bd10 | 1.00 | yes | yes |
| ans-ia02 | 1.00 | yes | yes |
| follow-03 | 1.00 | yes | yes |

Only 4 answers are covered by both and none is labelled as not supported: the contrast cannot show that the
judge detects unfaithful answers. The owner's labels are identical to earlier AI proposals. The mapping was
regenerated offline with `source_review prepare` on a disposable database; its default prompt path points to
the change archived on 2026-12-07, so `--prompt` was passed (the tool was not changed).

## Comparison of the baseline against itself (task 6.5)
Exit 0: no incompatible field, no regression, nothing to review, 96 judged differences, all 0.00.

## Limits
TD-118, open. In short: the judge is the generator model; coverage does not see added or wrong statements, does
not see the question and errs in both directions; relevancy measures paraphrase distance; one author wrote
cases and references; 32 cases of fictitious material.

## Recommendation
- **Use of the baseline:** keep it as the reference for changes. Review every flagged case by reading the trace;
  do not use a mean, and above all not coverage, as a threshold.
- **KAN-5: GO to close, with the gaps below accepted by the owner.** It is not closed yet: commit, pull request
  with CI, merge and archive are not authorised.

| KAN-5 asks | State |
|---|---|
| Reuse golden set and evaluations | Met |
| RAGAS first, DeepEval as alternative | Met: RAGAS passed G1 to G6; DeepEval not added |
| Faithfulness, relevancy | Measured |
| Retrieval, citation quality | Taken from the existing deterministic figures of the source report |
| Accuracy | **Not measured.** Replaced by reference answer coverage (owner decision); the owner's next story is a DeepEval comparison that puts accuracy first |
| Latency and tokens | **Implemented and tested with a fake model; no figure of the generator.** Task 6.4 postponed by the owner; the judge tokens are measured |
| Independent environment | Met |
| CI/CD | Later story, as approved |
| OpenSpec + SpecBoot, 5173 untouched | Met |

## Owner decision (2026-12-23)
The owner accepted the two gaps of the recommendation above (accuracy is not measured; there is no real figure
of the generator's latency or tokens) with task 6.4 postponed, and authorised commit, push and the pull request
to `main`. Merge and archive are not authorised. TD-118 stays open. This replaces the sentence above that says
commit and pull request are not authorised.
