# Owner decisions closing the experimental implementation

- Date: 2026-11-29. Source: the owner's written instruction in the session. Paraphrased in English.

| # | Decision |
|---|---|
| 1 | The documented performance risk is accepted **only** to integrate and test the experimental feature with fictitious data and the switches off |
| 2 | That performance is not accepted for real use and its technical debt is not closed |
| 3 | The analysis by matches with the catalogue of expressions is approved; false positives and negatives are experimental limitations |
| 4 | The profiling exception is restricted to this experimental feature and authorises no real data |
| 5 | The revised Spanish copy is approved, including the warning on negations and limitations |
| 6 | Answers are used only to extract their citation metadata |
| 7 | TD-078 to TD-082 stay open; no production risk is accepted |
| 8 | The independent pedagogical validation and the legal evaluation stay pending |

Not authorised: commit, push, Pull Request, merge, deployment, archive.

## Approved copy

The `signals` block of `frontend/src/lib/strings.es.ts`, sha256 of the block (LF line ends):
`b883e1d729d8ec7a80966519d03ff99dc6d054a8349ab0962ef7561b8781e052`. The view also reuses sentences of the topic ranking for empty and omitted documents,
approved with that change. A later change of the block needs a new approval.

## The Major finding on performance

**Accepted risk, not mitigated**, for the scope of decision 1 only (TD-082). One read of 50,000
answers with hostile questions reaches 15.1 s; eight concurrent reads 25 s at 10,000 and 128 s at
50,000; up to 5.7 times the topic ranking.
