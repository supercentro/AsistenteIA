# Functional test guide by role (scenario `[PRUEBA]`, 2026-12-20)

Local application: `http://localhost:5173`. Every account is synthetic (`@seed.example.com`); the credentials are in the harness world file outside the repository (`~/AsistenteIA-local/eav/window/world.json`, never in the repository); the administrator is the one the owner created with MFA.

Accounts: teacher01 owns `[PRUEBA] Bases de Datos`, teacher02 owns `[PRUEBA] Inteligencia Artificial`; student01..student12 are enrolled in both. Profiles of the students: 01 strong (about 90 %), 02 medium (60 %), 03 weak (25 %), 04 improving (3 attempts on document 1: 30 %, 50 %, 80 %), 05 declining (3 attempts on document 2: 80 %, 60 %, 30 %), 06 irregular (document 3: 50 %, 20 %, 70 %), 07 reads only, 08 no practice, 09 one document at 100 %, 10 two documents at 50 %, 11 document 4 with 3 attempts (40, 40, 60), 12 broad (70 %).

**Time rule.** Teacher aggregates (functionalities 2, 3, 4 and 5) show only ended weeks (Monday to Sunday UTC, ended one hour after Sunday). The activity of this load belongs to the week 14-20 December: **from Monday 21 December 01:00 UTC (Sunday 22:00 local) on**. Before that, expect an empty or "no ended week" state, which is correct. Student views (6 to 11) appear at once.

## Administrator (admin account with MFA)
| # | Functionality | Steps | Expected |
|---|---|---|---|
| 1 | Usage metering and dashboard | Log in with password and 6-digit code; open the usage dashboard | Aggregates by day and model of Gemini calls: 11 counted (8 successful, 1 timeout, 1 provider error with 2 attempts, plus any later call), tokens and latencies; nothing per student, teacher, subject or conversation. The substitute-model chats of the scenario are not counted. An administrator reaches no subject, document or conversation |
Negative checks: a teacher or student opening the dashboard route gets a refusal; the administrator gets "not found" on teacher routes.

## Teacher (teacher01 or teacher02, in their own subject)
| # | Functionality | Steps | Expected |
|---|---|---|---|
| 2 | Activity metrics | Open the subject's activity view (after 01:00 UTC 21 Dec) | 12 enrolled, 12 active, 84 questions in the week 14-20 Dec; no-material rate 2.4% (2 of 84, read on 2026-12-21); the "answers without a cited source" rate shows 100% here (TD-116: the substitute model writes no markers, expected, not a defect); the weekly chart shows the week of 14 December with 84 and the earlier weeks as hidden (below the minimum group); a figure below the minimum group of 5 is hidden |
| 3 | Frequent topics | Open the topics ranking | Up to 5 topics ordered by answers that cite them; Bases de Datos: expect "Algebra relacional", "Agregaciones y GROUP BY", "Propiedades ACID" and "JOIN y combinacion de tablas" among the first (12, 12, 10 and 9 students asked; the exact order depends on which fragments are cited). **Real result of 2026-12-21 on this persistent database: the ranking is EMPTY (TD-116)**: the answers of the substitute model carry no citation markers, so no answer counts as citing a topic; the isolated demo environment (which adds markers on its own copy) shows the ranking; topics asked by fewer than 5 students (Relaciones, Dependencias funcionales, Indices B-tree, Aislamiento) do not appear. Inteligencia Artificial: "Busqueda local y optimizacion", "Sobreajuste y regularizacion", "Precision, exhaustividad y F1", "Clasificacion y arboles de decision" |
| 4 | Difficulty signals | Open the signals view | A signal only where at least 5 students stated not understanding and at least 5 asked without it: Bases de Datos "Algebra relacional" (7 of 12), "Agregaciones y GROUP BY" (6 of 12), "Propiedades ACID" (5 of 10) **(designed values; on this persistent database the view is EMPTY for the same reason as the ranking, TD-116: see the scenario report section 8; they appear in the isolated demo)**; Inteligencia Artificial "Busqueda local y optimizacion" (7 of 12), "Sobreajuste y regularizacion" (6 of 12), "Precision, exhaustividad y F1" (5 of 10). "Clasificacion... / Regresion lineal" (3 of 6) and "Redes convolucionales" (2 of 8) must NOT show a signal. Always an indication with false positives and negatives; no student names |
| 5 | Pedagogical suggestions for the teacher | Open the suggestions panel | Fixed-rule texts composed in the browser from the ranking and the signals (no model): suggestions for the signalled topics above; nothing individual |
| 7 | Practice question bank | Open a document's questions | Published questions with sources and explanations: 6 per document in both subjects (24 each). Edit one: it returns to draft and must be published again. Withdraw one: students stop seeing it. A new generation costs one Gemini call and can time out |
Negative checks: teacher02 cannot open teacher01's subjects; no teacher view lists messages, students or practice attempts.

## Student (any of student01..12)
| # | Functionality | Steps | Expected |
|---|---|---|---|
| 6 | Explanation preferences | In a subject choose an explanation preference and ask a question | Value stored per student and subject, deletable; the answer still cites its sources. Nothing is preloaded |
| 8 | Practice | Open a document's practice | The published questions; answers are checked in the browser and not sent until you save; review suggestions say "too few answers" with fewer than 3 answered |
| 9 | History | Save a practice, open the history | student04: 6 attempts; student01: 4; student09: 1; student07 and student08: none. Compare two attempts; delete one |
| 10 | Progress and evolution | Open progress, overview and a document's evolution | student04 document 1: three points (all on the same day, a limit of using real dates), difference shown from 3 attempts; coverage of published questions; overview of both subjects; student08: empty state |
| 11 | Adaptive recommendations | Open the recommendations of a subject | At most 5, four fixed rules: student01, 02, 12: `look` (fragments to read again); student03: `reinforce` x4; student05: reinforce, look, look, start; student09: `start` x3; student10: reinforce x2, start x2; student07/08: none |
| 12 | (administrator, see above) | | |
Negative checks: a student sees only their own history; the chat of an unenrolled subject is refused; the chat of a question outside the material answers "no material" without calling the model.

## What to report
For each functionality: expected vs seen, errors, confusing texts, missing features (for example the absence of question difficulty levels) and the experience. The stage B limits stay: synthetic data only, TD-104 (questions are not human-reviewed), no real students (R-D10).
