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

Playwright MCP was used on three screens (teacher activity page in the first run; administrator usage and student practice list in the second pass), no console error; screenshots `evidence/results/eav-*.png`.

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

`evidence/suite_deps.py` (30 checks, 0 failures): signals with any of activity or topics off, practice without questions, saved practice without practice, progress without saved practice and adaptive recommendations without progress all answer 404; with every prerequisite on they answer 200.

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
| 12 | Usage dashboard | PASS WITH GAPS: the text alternative of the charts was **not** checked in the browser (text alternative later checked with mocks, task 9.2, see Closure of stage A) | phase 5, `admin-usage` spec |

Playwright MCP walked three screens (see the second pass); the other screens (topics, signals, suggestions, preferences, saved practice, progress) are covered by the committed real-backend specs, not by MCP snapshots, so tasks 5.4, 6.3, 7.2 and 8.6 rest on those specs plus the three MCP screens. The run output is `evidence/results/playwright-real-backend.txt`.

## Notes on the independent review (task 12.2)

The first review returned FAIL with three Majors, all in reports and tasks. Handled: (a) the curl row "stale revision -> 200": the earlier "owner defines" write repeated the stored definition, which does not raise the revision, so the next write with that revision was current, not stale; the stale case is asserted by phase 1b `2-stale` (409) and the script now documents it; (b) task 1.2 now quotes the owner's authorisation; (c) tasks 9.2 and 11.4 were unticked and this report now has a verdict per functionality. Minor findings handled: `failing-run.txt` regenerated, the port guard added to `syntheticWorld.ts` (it also needs `E2E_BASE_URL`), the signals spec rewritten (it navigates inside the application and asserts that no aggregate endpoint answers 200; re-run: pass), the docs wording softened, F-3 reclassified. The entries in `docs/technical-debt.md` and `docs/lessons-learned.md` were added in the second pass (authorised 2026-12-19).

## Setup evidence (tasks 2.2, 3.2, 3.3, 4.3)

- 2.2 failing run: `evidence/results/failing-run.txt` (11 failed, 5 passed) was produced before any switch was turned on.
- 3.2 images: `asistenteia-eav-api:e291c64` 71f8aa5fcce8, `asistenteia-eav-worker:e291c64` d7c571620919, `asistenteia-eav-frontend:e291c64` 286edd0649a7, database `pgvector/pgvector:0.8.7-pg15` 47af0b65960b.
- 3.3 isolation: `stack.sh up` checks the cluster with `db-verify`, the network is `Internal=true`, no provider key is in any environment, an outbound call from the API container failed, and ports 5173, 8000, 5442 and 5434 are refused; the owner's state is identical before and after.
- 4.3 data: `evidence/results/seed.jsonl` (77 checks: counts by role, all addresses `@eav.example.com`, documents `ready`, enrolments).

## Second pass (owner's authorisation of 2026-12-19: complete the pending controls)

- **Correction found while rehearsing**: `LEARNING_PROGRESS_ENABLED` gates the evolution (`practice-evolution`) and the overview (`practice-overview`); `practice-progress` belongs to the saved-practice switch. The dependency suite had used `practice-progress` for "progress", so its progress cases proved only that history was missing. `suite_deps.py` now uses the overview and two cases were added (history without progress answers 404; with progress 200): 30 checks, 0 failures. The other suites assert the routes with all prerequisites on and are unaffected.
- **Task 10.3 (rehearsal of the stage B scripts)**: `evidence/stage-b/` holds `activate-switch.sh` (writes an override file outside the repository, recreates only `backend` and `frontend` with `docker compose ... up -d --no-deps --no-build`, fails if the database or worker container id changes), `rollback.sh` (the same command without the override), a rehearsal compose file that stands in for the two services, `smoke.py` and `rehearse.sh`. The rehearsal ran the twelve switches one at a time in the order of design D8, with a smoke check before (404) and after (200) each, then the rollback and ten more 404 checks: 12 activations, 2 rollbacks, 32 smoke checks, 0 failures, guarded containers unchanged every time. SHA-256 of the scripts as rehearsed: `evidence/stage-b/rehearsal-checksums.txt`. What it does not prove: the owner's compose file (its bind mounts, build targets and env files) was not used; stage B step 13.1 must run the preflight against it before the first activation.
- **Task 11.4 (Playwright MCP)**: three screens walked with MCP and zero console errors: teacher activity, administrator usage (with the second step), student practice list (`evidence/results/eav-*.png`); plus the committed suite (12 passed, 2 environment failures, see above).
- **Task 9.2 (superseded by the Closure of stage A, where it is checked with mocks)**: the usage screen showed its text table ("Detalle por día y modelo") and the indicators, but the chart tables ("Llamadas y fallos por día" and the cost table) appear only for provider days, and the substitute model produces none, so the text alternative of the charts can only be checked in stage B or with the mocked suite.
- **Owner decisions of 2026-12-19**: `technical-debt.md` (TD-115) and `lessons-learned.md` (L84 to L86) updated; for stage B the real activity dates are respected and the first figures appear after the next week boundary (no date shift on the persistent database).
- Leftover handling: the run folder kept two files of the rehearsal (`web.base.env`, the override); they were removed by literal name and `stack.sh down` now lists them. No container, network, volume or file of any run remains and `state.sh` is identical before and after.

## Second independent review (task 12.2)

Verdict of the second review: PASS WITH GAPS, formally FAIL until three Majors were handled; no Blocker and no safety problem in the stage B scripts. Handled: TD-115 rewritten with the seven columns; the Rollback paragraph of the development guide now points to the rehearsed scripts; the stale sentences about MCP and the register were reconciled; run output saved. Dispositions and residuals:

- **F-3 (main-flow E2E and the real 429 test cannot pass on the stage A stack)** is not a defect of the application. Disposition: it is a MUST gate to be met in stage B against the real provider and the real limits (TD-115 item 4); the owner accepted this disposition on 2026-12-19 (see Closure of stage A).
- The rehearsal proves only the activate and rollback scripts byte for byte; `smoke.py` uses the disposable harness and cannot run on the owner's stack, so a stage B smoke check has to be written under 13.x, as do the backup, account, approval and purge-unchanged steps (13.2 to 13.5, 13.15).
- `GUARD_CONTAINERS` is optional in the scripts (an unset value guards nothing); stage B must set it. The rehearsal did not re-check that metering and the browser-only switch are off after the rollback, and the recommendations smoke proves the container environment, not the page. Changing the scripts would change the checksums, so this was left as a note.
- The index of `docs/lessons-learned.md` jumps from L80 to L84 (L81 to L83 have entries but no index rows); pre-existing; corrected in the Closure of stage A (rows L81 to L83 added).

## Closure of stage A (owner's instruction of 2026-12-19, second message)

- **F-3 accepted as a mandatory gate of stage B** (owner, TD-115 item 4): the committed main-flow E2E against the real provider and the real rate-limit test must pass in stage B before the change is considered delivered. It is not a defect of stage A.
- **Task 9.2 (text alternative of the charts), by mocks**: `frontend/e2e/admin-usage.mocked.spec.ts` (3 passed, run on a private port with the API origin stubbed; output in `evidence/results/admin-usage-mocked.txt`) asserts the tables "Llamadas y fallos por día" and "Coste estimado por día" (with "Desconocido" for unknown cost) and the budget states; `src/pages/AdminUsage.test.tsx` (14 passed) covers "the series as tables". The real stack cannot show them because the substitute model produces no provider day (see the second pass). Nothing else was re-run: the earlier controls were sufficient.
- **Index of `lessons-learned.md`**: rows L81 to L83 added (their sections already existed).
- **Independent confirmation of the three Majors**: see the section below.
