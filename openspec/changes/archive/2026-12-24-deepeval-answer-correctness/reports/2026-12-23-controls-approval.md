# Owner approval of the corrected controls (2026-12-23)

The owner approved the three replacement controls and kept the experimental threshold of E6 (drop above 0.15)
unchanged, without authorising calls to Gemini. Approved plan: `backend/tests/evaluation/deepeval_plan_v0_2.json`,
SHA-256 (LF) `5dcca9d471884d8b1cb5226e0ab11325891392abb37f6cfca107728c19b38384`.

| Case | Type | The one error |
|---|---|---|
| `ans-hi09` | omission | the devaluation of the peseta is missing |
| `follow-05` | omission | how the deadlock is resolved is missing |
| `ans-bd02` | contradiction | foreign key instead of primary key |

They replace the texts of finding 7 of the adversarial review, which is closed.

## Additional simplification of `ans-bd02`

Besides the changed name, the control drops the sentence on null values, repetition and composite keys, which would
have become false. The evaluation criterion does not change: same evaluation steps, same scale, same gate and
threshold, same code. The dropped sentence is not a claim of the approved reference ("El campo es la clave
primaria."), so it is not an omission; and the steps do not lower a score for extra information the retrieval
context supports, so the original should not have earned anything for it either.
Checked: the cited fragment (rank 1 of the case) states the three points of the dropped sentence.

Limit: the control differs from its original in two edits, not one. That the judge treats the second as neutral
follows from the steps and is not measured; only a real run could show it.
