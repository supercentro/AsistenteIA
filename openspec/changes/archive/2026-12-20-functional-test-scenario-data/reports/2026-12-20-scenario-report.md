# Functional test scenario: report (2026-12-20)

## 1. Result
Two synthetic subjects were loaded on the owner's local stack (database persistent, 12 switches on, Gemini provider) with the owner's authorisation of 2026-12-20: `[PRUEBA] Bases de Datos` (complete) and `[PRUEBA] Inteligencia Artificial` (complete after the two generations the owner authorised later the same day, see 4). Nothing outside those subjects, no personal account and no `[EAV]` or `[DEMO]` data was changed. No application code, standard, skill, hook or workflow file was touched.

| | Bases de Datos | Inteligencia Artificial |
|---|---|---|
| Teacher (owner of the subject) | teacher01 | teacher02 |
| PDF documents / topics (bookmarks) | 4 / 12 | 4 / 12 |
| Enrolled synthetic students | 12 | 12 |
| Conversations with answers (substitute model, real sources) | 84 | 84 |
| Published practice questions | 24 (6 per document) | 24 (6 per document) |
| Saved practice attempts | 37 | 37 |

## 2. Time check against the code
`activity_service.py`: weekly buckets Monday to Sunday UTC, the open week is never shown, and a week counts as ended one hour after its Sunday (`ENDED_GRACE`, `ended_weeks_today`). The load ended on 2026-12-20 before 00:00 UTC of Monday 2026-12-21 (21:00 local), so every question belongs to the week 14-20 December and the teacher aggregates show it from 01:00 UTC of 21 December (22:00 local of 20 December). Students are approved since 2026-12-19 (eligibility is forward-only), so their activity counts.

## 3. How it was done (existing mechanisms reused)
Backup first (`asistenteia_stageB_20261220T152302Z`, verified, disposable restore proof equal table by table; nothing restored on the owner's database), accounts of the world file of stage B, `scenario_seed.py` (public API: subjects, upload, enrolment, topics from the PDF bookmarks, 3 per document), `second_api.py` (temporary API with the substitute model, no Gemini, removed afterwards) fed by plans of `scenario_chat_plan.py` (the fixture with the synthetic logins that `second_api.py load --fixture` reads is built by the harness, outside the repository, from the world file: `{"users": {"students": [<email and password of student01..student12 in the world file>]}, "subject_id": <contents of subject-<slug>.txt>}`; no script of the repository writes credentials), `scenario_questions.py` (one provider generation per document, count 6, `CHAT_LLM_MAX_ATTEMPTS=1` through an override outside the repository, restored afterwards) and `scenario_practice.py` (saved practice by profile, deterministic attempt keys). Content: `scenario_content.py` (8 documents, 24 pages, accents omitted like the stage B PDFs).

Chat design per subject (84 questions, 12 students): per topic, how many students ask and how many of them state they did not understand (catalogue phrases): below 5 students (suppressed groups), exactly 5, and the signal condition (at least 5 with a signal and at least 5 without) for three topics; two off-topic questions (no-material case).

## 4. Gemini budget and the stop
Counted calls 11 of 40 (4 before this step, 7 here; limit of the step 10). Six generations succeeded (6 questions stored, 0 discarded, 0 duplicates each). The seventh, `Inteligencia Artificial / 03-redes-neuronales.pdf`, returned 502 (the metering records `timeout`, 1 attempt): generation is a synchronous request (TD-104 item 3). It was **not retried** (no authorisation to retry), the loader stopped, the API stayed healthy and no feature rollback was applied (the closed list of advance-authorised rollbacks was not needed: no write was half done). The owner then authorised the two missing generations without automatic retry (`CHAT_LLM_MAX_ATTEMPTS=1` again, default restored afterwards): both succeeded (6 questions each, 0 discarded, 0 duplicates). Final count **13 of 40**; calls of this scenario 9 (limit of the step 10). The practice of the two documents was then saved (74 attempts reposted in total by deterministic keys; 19 new): both subjects now have 24 published questions and 37 saved attempts each.

## 5. Verification (read-only, by role)
Both subjects (after the completion): Inteligencia Artificial gives the same recommendations and history counts as Bases de Datos per student, evolutions of 3 points for students 04, 05, 06 and 11 on their documents, and teacher02 reads 6 published questions in each of the 4 documents and answers 200 on the three activity routes (figures after the week closes). Student04 (improving): history 6 attempts, evolution of the first document with 3 points, recommendations 4 (`look`); student01: 4 attempts, recommendations `look`; teacher01: `/activity`, `/activity/topics` and `/activity/signals` answer 200 (their figures will appear after the week closes; before that the window has no ended week). Recommendations by student of Bases de Datos: s01, s02, s12 `look` x4; s03 `reinforce` x4; s05 `reinforce, look, look, start`; s06 `reinforce, look, start, start`; s09 `start` x3; s10 `reinforce` x2 + `start` x2; s11 `look` + `start` x3; s07 and s08 none (no saved practice). History counts: s01 4, s02 4, s03 4, s04 6, s05 5, s06 4, s09 1, s10 2, s11 3, s12 4.

## 6. Findings (defects and missing features; not fixed here)
1. **No difficulty level** exists for practice questions (no field, no generation parameter). The request for questions of different levels cannot be met by the application; the guide classifies by content.
2. **Generation can time out** (one of seven calls): the teacher gets an error and nothing is stored, although the provider counted the call (TD-104 item 3). A teacher has no way to see that the call was counted.
3. **Evolution compressed in time**: with real dates all attempts have the same day; the evolution chart shows several points of one day.
4. **Chat answers are generic** with the substitute model (real citations, text of the fake model); judge answer quality only with the real provider.
5. The scenario material has no accents (like the stage B PDFs), a simplification of this scenario only.
6. The practice recommendations of the students who practised all documents are `look` only; the other kinds appear only for students with unanswered or weak documents (see 5). Another transient provider failure is possible: only one of nine generations timed out in this step.

## 7. Removal
The owner deletes the two `[PRUEBA]` subjects with their teachers (or asks for a removal change): conversations, documents, questions and saved practice of those subjects go with them; `[EAV]`, `[DEMO]` and personal data are untouched. A database restore is never done without the owner's explicit authorisation at that moment; the backup of this step is `asistenteia_stageB_20261220T152302Z` in `~/Backups/AsistenteIA` and `AsistenteIA-copy2`.

## 8. Real teacher metrics after the weekly close (read 2026-12-21 01:30 UTC, owner's stack, API as teacher01 and teacher02, no Gemini)
The week 14-20 December ended at 2026-12-21 01:00 UTC. Read-only calls to `/activity`, `/activity/topics` and `/activity/signals` (logins paced 7 s):

| Subject | Enrolled / active | Questions, week 14 Dec | No-material rate | Ranking of topics | Signals |
|---|---|---|---|---|---|
| [PRUEBA] Bases de Datos | 12 / 12 | 84 | 0.024 (2 of 84) | empty (12 topics defined) | empty |
| [PRUEBA] Inteligencia Artificial | 12 / 12 | 84 | 0.024 (2 of 84) | empty (12 topics defined) | empty |

The earlier eleven weeks show `count: null` (below the minimum group, suppressed), and `suppressed: true`; no figure per student appears. Activity matches the guide exactly (12 enrolled, 12 active, 84 questions, 2 without material).

**Divergence, expected and labelled (TD-116):** the guide predicted a ranking and three signals per subject. They are empty because the answers stored by the substitute model carry no `[n]` markers, so the application counts no answer as citing a topic (`no_cited_source_rate` is 1.0). This is a limit of the test data, not a defect of the application, and it is already recorded as TD-116 / L87. The ranking and the signals can be seen with the designed values in the isolated demo environment (change `functional-demo-environment`, markers added only on its own copy), or on the persistent database only with answers that really cite (the owner's Gemini chat). The guide was corrected accordingly (rows 2 to 4). Nothing was written to the database; Gemini calls stay at 13 of 40.
