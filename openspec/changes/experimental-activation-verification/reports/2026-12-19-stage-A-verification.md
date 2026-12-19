# Stage A verification report (disposable stack, fictitious data)

Change `experimental-activation-verification`, stage A only. Stage B, the archive and any change to the owner's stack were **not** done.

## Environment

- Images built from `main` at `e291c64` (`asistenteia-eav-{api,worker,frontend}:e291c64`), database `pgvector/pgvector:0.8.7-pg15` on tmpfs, own internal network, `APP_ENV=test`, `LLM_BACKEND=fake`, `EMBEDDER_BACKEND=fake`. No provider key, no outbound call (verified: the call fails). Rate limits were raised to `1000/minute`, so **real rate limiting was not exercised**.
- Two TCP relay containers (default bridge) publish `127.0.0.1:18000` and `127.0.0.1:15173`; they are the only components outside the internal network.
- Synthetic accounts only (`@eav.example.com`): 2 teachers, 1 administrator (MFA enrolled), 12 students, 1 outsider, 4 padders; 3 subjects.
- Aggregates cover only ended weeks and count only activity after the operator's approval, so the harness moves `messages.created_at`, `conversations.created_at` and `student_metrics_eligibility.approved_at` back by the same number of days on the **disposable** database (`shift_days`).
- Scripts, results and the state files are in `evidence/` (secrets and the credentials file are not).

## Results (clean run `evidence/results/run_all.txt`)

| Suite | Scope | Pass | Fail |
|---|---|---|---|
| seed | accounts, subjects, material, enrolments | 77 | 0 |
| baseline | all switches off: 12 routes 404, deletions work, chat cites | 25 | 0 |
| phase 1 | activity + eligibility (4 vs 5 approved, padders F8, revoke and re-approve, denied cases) | 34 | 0 |
| phase 1b | topics and ranking (bookmarks, manual, invalid input, 4 vs 5 students, padding) | 36 | 0 |
| phase 2 | signals (5/5 listed, 4 and 8-of-12 not listed, denied and polite wording, no leak) | 17 | 0 |
| phase 3 | preferences (closed options, isolation, consent, erasure) | 24 | 0 |
| phase 4 | practice questions, student practice, saved practice, progress, recommendations | 78 | 0 |
| phase 5 | metering and administrator dashboard (MFA) | 27 | 0 |
| phase 6 | all twelve on; rollback D8; back on | 40 | 0 |
| Playwright `real-backend` | against 15173/18000, `--workers=1` | 12 | 2 (explained) |
| curl table | 54 requests, all twelve on (`evidence/results/curl-table.txt`) | n/a | n/a |

TDD evidence (task 2): `evidence/results/failing-run.txt` is the run before any switch was on (11 authorised-role checks answered 404, the 5 denied checks already passed); the harness mutation check turned a deliberately wrong expectation into a FAIL (`mutation-check.jsonl`).

## Playwright real-backend (task 11.4)

12 passed (the five new specs and the earlier real-backend ones), 1 skipped (token expiry needs a short expiry), 1 did not run (depends on the failed main flow), 2 failed for reasons of the stage A environment, not of the application:

1. `main-flow.real-backend` expects the quoted sentence of the document in the answer; the substitute model never quotes it and the citation panel is collapsed (element found, "hidden"). It needs the real provider (stage B).
2. `real-backend` "a real 429" needs the real rate limit, raised here.

Playwright MCP was also used once (teacher signs in, opens the activity page, no console error); screenshot `evidence/results/eav-teacher-activity.png`.

## Findings (none fixed here; each goes to `/opsx:update` or a new change)

| # | Class | Finding |
|---|---|---|
| F-1 | Question (blocks a good stage B demo) | The aggregates need ended weeks and approvals made before the activity. On the owner's persistent database the figures will stay empty for the first days unless the owner accepts either waiting for the next week boundary or a documented time shift of synthetic rows. Decision for stage B. |
| F-2 | Minor (tests) | `real-backend` specs that share one teacher fail intermittently when run in parallel: a logout of one raises the token version and ends the sessions of the others (seen once in `teacher-materials`). Run with `--workers=1`. |
| F-3 | Major (tests) | `main-flow.real-backend` and the 429 test assume the real provider and real limits (see above). The committed main-flow E2E (MUST gate of section 9.2) cannot pass with the substitute model: it must be run against the real provider in stage B, and the specs should say so in a skip condition. |
| F-4 | Note | A TOTP code is accepted once; two administrator sign-ins in the same 30 s window fail the second. Operationally harmless; the harness waits for the next window. |
| F-5 | Note | Practice generation with the substitute model returns no new draft when its fixed texts already exist (201 with empty list): the quality of real generation is not covered (TD-104). |
| F-6 | Note | Local unit failures (missing `langchain_text_splitters`, worker, Windows parameter ids) are listed in the unit report; CI is the authority. |

No defect of the application was found: every status code, minimum group, eligibility, isolation and rollback behaviour matched the specs.

## Not proven

Real model quality (TD-104), real rate limits, Gemini quota and cost, behaviour with real students (R-D10 and the TD list), approval of the policy wording `2026-12-v3`.

## Dependencies of the switches (tasks 6.1, 8.2 to 8.5)

`evidence/suite_deps.py` (26 checks, 0 failures): signals with any of activity or topics off, practice without questions, saved practice without practice, progress without saved practice and adaptive recommendations without progress all answer 404; with every prerequisite on they answer 200.

## Verdict per functionality (stage A, substitute models)

| # | Functionality | Verdict | Evidence |
|---|---|---|---|
| 1 | Teacher activity | PASS | phase 1, curl table, `teacher-aggregates` spec, MCP screenshot |
| 2 | Topics and ranking | PASS | phase 1b, curl table, `teacher-aggregates` spec |
| 3 | Learning signals | PASS (catalogue wording only as specified) | phase 2, deps, `teacher-aggregates` spec |
| 4 | Teacher suggestions | PASS WITH GAPS: page opens and shows no student; its content rules are only covered by the mocked suite | `teacher-aggregates` spec |
| 5 | Preferences | PASS | phase 3, `student-preferences` spec |
| 6 | Practice questions | PASS WITH GAPS: substitute model only (TD-104) | phase 4, curl table |
| 7 | Student practice | PASS | phase 4, `student-practice-flow` spec (nothing sent before an explicit save) |
| 8 | Saved practice | PASS | phase 4, curl table |
| 9 | Learning progress | PASS | phase 4 |
| 10 | Adaptive recommendations | PASS | phase 4, deps |
| 11 | Usage metering | PASS | phase 5, phase 6 |
| 12 | Usage dashboard | PASS WITH GAPS: the text alternative of the charts was **not** checked in the browser (task 9.2 left open) | phase 5, `admin-usage` spec |

Only one Playwright MCP session was run (teacher activity page); the other screens are covered by the committed real-backend specs, not by MCP snapshots (task 11.4 left open for that reason and for the two environment failures above).

## Notes on the independent review (task 12.2)

The first review returned FAIL with three Majors, all in reports and tasks. Handled: (a) the curl row "stale revision -> 200": the earlier "owner defines" write repeated the stored definition, which does not raise the revision, so the next write with that revision was current, not stale; the stale case is asserted by phase 1b `2-stale` (409) and the script now documents it; (b) task 1.2 now quotes the owner's authorisation; (c) tasks 9.2 and 11.4 were unticked and this report now has a verdict per functionality. Minor findings handled: `failing-run.txt` regenerated, the port guard added to `syntheticWorld.ts` (it also needs `E2E_BASE_URL`), the signals spec rewritten (it navigates inside the application and asserts that no aggregate endpoint answers 200; re-run: pass), the docs wording softened, F-3 reclassified. Not handled yet: entries in `docs/technical-debt.md` and `docs/lessons-learned.md` (task 12.1, to do with the owner's approval before archive); a second review of the corrected files has not been run, so 12.2 stays open.

## Setup evidence (tasks 2.2, 3.2, 3.3, 4.3)

- 2.2 failing run: `evidence/results/failing-run.txt` (11 failed, 5 passed) was produced before any switch was turned on.
- 3.2 images: `asistenteia-eav-api:e291c64` 71f8aa5fcce8, `asistenteia-eav-worker:e291c64` d7c571620919, `asistenteia-eav-frontend:e291c64` 286edd0649a7, database `pgvector/pgvector:0.8.7-pg15` 47af0b65960b.
- 3.3 isolation: `stack.sh up` checks the cluster with `db-verify`, the network is `Internal=true`, no provider key is in any environment, an outbound call from the API container failed, and ports 5173, 8000, 5442 and 5434 are refused; the owner's state is identical before and after.
- 4.3 data: `evidence/results/seed.jsonl` (77 checks: counts by role, all addresses `@eav.example.com`, documents `ready`, enrolments).
