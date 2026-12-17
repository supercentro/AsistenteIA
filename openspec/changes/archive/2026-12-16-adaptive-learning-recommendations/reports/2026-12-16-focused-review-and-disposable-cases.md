# Focused review of the Major fix, and two cases on a disposable environment (2026-12-16)

Code under review: `main` at `c1e99d1`. Nothing in the code was changed.

## Over-five case of task 6.1 (was missing from the curl report)

`2026-12-16-disposable-cases.sh` (output in `.txt`): real Uvicorn server with the factory, PostgreSQL 15 with pgvector at migration 0018, fake model, five switches on, fictitious data. New containers and network, no published ports, removed afterwards. 7 candidates give `total` 7 and 5 items: **PASS**. The requests are made from Python, not curl. The server connects as the database superuser (`APP_ENV=test`), so this run proves nothing about privileges; the privilege gate covers that. Documents and questions are inserted with SQL.

## Focused independent review of finding 1 of `2026-12-16-adversarial-review.md`

Reviewer: a separate subagent with a clean context, read-only, no tests run. Verdict on the fix: **FAIL**.

| # | Severity | Finding |
|---|---|---|
| F1 | Major | The fix filters by **document**: a topic whose questions were deleted or returned to draft is still recommended while its document has any published question. `latest_answers` does not look at the questions. Dead topics can also sit first and take places under the cap of 5 |
| F2 | Major | The delta spec ("A topic to reinforce", "A topic to look at"), `docs/api-spec.yml` and `design.md` do not state the published-question condition that the code applies |
| F3 | Minor | TD-111 item 8 and the first review understate what remains |
| F4 | Minor | The mutation of the fix is recorded in one sentence, with no raw output, and the mutation script does not contain it |
| F5 | Question | The rule to apply: count only answers whose question is still published (also handles a partly withdrawn topic), or require a published question for the pair (document, title) |

## Reproduction of F1 by the implementing side

Same environment and output file. One document with topics `Keys` and `Joins`; 3 wrong answers on `Keys`; the 3 `Keys` questions set to draft (by SQL, standing for the teacher's edit); then every published question answered right. `reinforce Keys` is still returned: **F1 confirmed**. Deletion and partial withdrawal inside a topic were not reproduced.

## Consequence

A Major is open, so the change **cannot be closed** (`docs/base-standards.md` 9.8): no sync and no archive. The statement "Open blockers or majors after the fixes: none" of the first review is superseded by this report. Fixing it changes behaviour and needs the owner's decision on F5 and an authorisation to change code. The feature is off by default and no student uses it.
