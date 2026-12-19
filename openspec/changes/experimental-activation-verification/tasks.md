# Tasks

> Planned on 2026-12-18; **the owner approved the planning the same day** (12 synthetic students, substitute models in stage A, the new Playwright specs, Gemini kept on the operative stack, personal accounts preserved). **Nothing below is authorised for execution yet.** Section 1 holds the owner's decisions. Sections 2 to 12 are stage A (disposable stack, substitute providers, synthetic data) and need the owner's authorisation to start. Section 13 is stage B (the owner's stack at port 5173): **each task of it needs its own explicit authorisation** and none is executed together with another unless the owner says so. No task changes application code, a migration, a standard, a skill, a hook or `openspec/config.yaml`.

> **Stage B planning, 2026-12-19 (owner):** B2 option A (the activity of the 12 synthetic students is produced with the substitute model through a temporary second API, no Gemini call), Gemini for the real functional tests only, global switches on the local experimental stack, and **real dates** (no date shift on the persistent database). The plan is in `reports/stage-B-plan.md`. Still pending and **not decided**: Gemini limits (1.3), policy wording (1.4), administrator (1.6) and execution window (1.7). Nothing of section 13 is authorised.

## 0. Branch (MANDATORY - FIRST STEP)

- [x] 0.1 Step 0: branch `feature/experimental-activation-verification` from `main` (the planning branch was created from `2595a55` in worktree `AsistenteIA-eav-wt`; the apply session verifies it is up to date with `origin/main` and rebases before starting). Verify: `git branch --show-current` and `git status --porcelain` clean.
- [x] 0.2 Check, before any step that starts containers: `git worktree list` (the two research worktrees are locked and untouched), the owner's containers and ports (5173, 8000, 5442, 5434) are only read with `docker ps` and never stopped, and the 8 personal files of the main folder are untouched.

## 1. Owner decisions and authorisations (the agent cannot do these)

- [x] 1.1 *(Done 2026-12-18 for stage A: the owner approved the planning with 12 synthetic students and kept their personal accounts out of the verification, so the owner's accounts are not approved (D7). O2 and O5 stay open for stage B.)* The owner approves the design D1 to D10, or changes them, and answers the open questions O2, O3 and O5. Verify: `reports/2026-12-18-step-1-decisions.md`.
- [x] 1.2 The owner authorises **the execution** of stage A: build and run the disposable stack, the synthetic data, the new real-backend Playwright specs (D9) and the reports. *(2026-12-18: the planning, the 12 students, the substitute models and the new Playwright specs are approved; the execution is NOT yet authorised.)* *(2026-12-18, later message of the owner: "continuá con /opsx:apply experimental-activation-verification, exclusivamente para la etapa A ... No autorizo la etapa B, el archive ni modificaciones en mi stack operativo": stage A is authorised.)* Verify: the authorisation of the execution is quoted in `reports/`.
- [ ] 1.3 The owner decides the Gemini safeguards that this change cannot set (D5): a quota in their own Google account, and the number of questions they accept. Verify: recorded in `step-1-decisions.md`.
- [ ] 1.4 The owner approves the exact wording of the privacy policy `2026-12-v3` (D10), or says that the three dependent functionalities stay off. Verify: recorded; without it, tasks 13.12 to 13.14 are not executed.
- [ ] 1.5 For each task of section 13 the owner gives a separate authorisation when it is reached (the report quotes it). Verify: no task of section 13 is ticked without its quotation.
- [ ] 1.6 The owner decides the administrator account: the (synthetic) address, where the one-time MFA secret and the credentials file are kept (outside the repository), and who enrols the MFA (D13). Verify: recorded in `step-1-decisions.md`; without it 13.15 is not executed and switch 12 stays off.
- [ ] 1.7 The owner decides the execution window: date and hours, that they are present, and the cut-off before which the approvals and the questions must be done to count in the week that ends on Sunday 2026-12-20 (D11). Verify: recorded in `step-1-decisions.md`.

## 2. Tests first: the checks of the verification (written before the stack exists)

- [x] 2.1 Write the verification scripts as a table of checks, one row per scenario of the spec (request, role, expected status, expected body property), outside the repository and copied to `reports/` at the end: baseline with every switch off; each dependency (a switch on with its prerequisite off); each denied case; the minimum groups (4, 5, 4 after revocation); signals 5/4 and 5/5; the F8 vector; practice without saving; the approvals counting only from their time.
- [x] 2.2 Run the checks against the stack of section 3 with every switch off **before** switching anything on, and record the failing run: every functionality check must fail with 404 or absent, and the denied-case checks must pass already. Verify: the report `reports/2026-12-XX-step-2-failing-run.md` lists the failing checks (command, count, summary).
- [x] 2.3 Mutation check of the harness itself: temporarily make a check assert the wrong status and show that the run fails, then revert. Verify: noted in the report.

## 3. The disposable stack

- [x] 3.1 Record the state of the owner's stack read-only before starting: container ids and start times, `alembic_version`, per-table fingerprints, the value of every switch in the API, worker and frontend environments, and the scheduled purge configuration hash. Verify: file saved in `reports/` (no row content).
- [x] 3.2 Build the images of `main` (`257b738` or the current `origin/main`) under new tags and record their ids, and the id of the images that run on 5173. Verify: ids in the report; no existing tag moved.
- [x] 3.3 Create the Compose project `asistenteia-eav` with an internal network, ports 18000 and 15173 (refuse a taken port or a foreign network name), a PostgreSQL 15 with pgvector on a temporary volume, `APP_ENV=test`, `LLM_BACKEND=fake`, `EMBEDDER_BACKEND=fake` with the `ALLOW_FAKE_*` guards, no provider key, and the production roles. Verify: `assert_disposable_cluster.py` (or the equivalent check) passes; the migration runs to `0019`; `db-verify` has no findings; `alembic check` is run on CI (the launcher is blocked locally).
- [x] 3.4 Start API, worker and frontend with every switch off and run the baseline of 2.2. Verify: health 200, 401 without a token, the twelve groups of routes answer 404.

## 4. Synthetic data

- [x] 4.1 Seeding script (outside the repository, refuses an address outside the reserved domain): 12 or more students, 2 teachers, 1 administrator (`create-admin` with the password on stdin, MFA enrolled), 2 subjects, enrolments, three synthetic PDFs (two with bookmarks and one without), upload and wait for the worker. Credentials go to a file outside the repository.
- [x] 4.2 Every student accepts the current policy version through the API. Verify: a student that has not accepted is refused by the chat and the practice routes (denied case).
- [x] 4.3 Verify the load: counts per role, no address outside the reserved domain, nothing approved, fingerprints before and after the later phases. Verify: report `step-4-data.md`.

## 5. Phase 1: teacher activity, topics and eligibility (switches 1 and 2)

- [x] 5.1 Switch the activity on: with nobody approved every figure is withheld; approve 4, 5 students with the stdin list; revoke one; verify the 404 of the dependent topics switch while the activity is off.
- [x] 5.2 Activity before the approval does not count; activity after it does; `enrolled_students` shows no eligibility; the F8 vector (a teacher with padded accounts) shows nothing; a student, a teacher of another subject and an anonymous caller are refused.
- [x] 5.3 Switch the topics on: define topics by bookmarks and by the owner, the ranking of at most 5 topics with at least 5 students behind each, the one without bookmarks reported, concurrent edit conflict, untrusted titles. Denied cases as in 5.2.
- [x] 5.4 Browser: Playwright MCP walk of the teacher views and a committed real-backend spec `frontend/e2e/teacher-aggregates.real-backend.spec.ts`. Verify: snapshots in `reports/`.

## 6. Phase 2: signals and teacher suggestions (switches 3 and 4)

- [x] 6.1 Switch the signals on with the activity or the topics off and show the refusal; then on; five students with a signal and four without in a topic (not listed) and five and five (listed); the answers of the denied roles; no question text or student in any body or log.
- [x] 6.2 Switch the browser-only suggestions on (`VITE_TEACHER_RECOMMENDATIONS_ENABLED`): the sections deepen and reinforce, the statement that absence is not evidence, no suggestion when a source is missing; the backend has no route for them (404 on any invented path).
- [x] 6.3 Browser: Playwright MCP and a committed spec `frontend/e2e/teacher-signals.real-backend.spec.ts`.

## 7. Phase 3: student preferences (switch 5)

- [x] 7.1 Off: 404 on both routes, the two deletion routes work. On: a student sets, reads and deletes preferences of a subject where they are enrolled; the chat prompt uses constants only; a student not enrolled and another student's preferences are refused; the grounding and citation rules prevail.
- [x] 7.2 Browser: Playwright MCP and a committed spec `frontend/e2e/student-preferences.real-backend.spec.ts`.

## 8. Phase 4: practice questions, practice, history, progress and recommendations (switches 6 to 10)

- [x] 8.1 Practice questions: the teacher generates (substitute model, or the fixture of D4, decided in O1 and recorded), reviews, edits, publishes and withdraws; the generation limit; a teacher of another subject and a student are refused; the validation rejects a question without a source.
- [x] 8.2 Student practice: with the practice questions off, 404; on, an enrolled student with the current consent practises, answers are checked in the browser and **no request carries them**; a student not enrolled and one without consent are refused.
- [x] 8.3 Practice history: saving is explicit, needs the three switches, is graded by the server, twice stores once, changed questions do not count; a student reads and deletes only their own; deleting works with the switch off; no teacher or administrator reads it.
- [x] 8.4 Learning progress: with each prerequisite off, the documented refusal; on, the evolution per document, the coverage and the overview; derived on reading and stored nowhere (the table counts do not change).
- [x] 8.5 Adaptive recommendations: at most 5 by the four rules, each says why, none without saved practice, only the student's own; nothing stored.
- [x] 8.6 Browser: Playwright MCP and committed specs `frontend/e2e/student-practice-flow.real-backend.spec.ts` (practice, history, progress, recommendations).

## 9. Phase 5: usage metering and dashboard (switches 11 and 12)

- [x] 9.1 Metering on: one row per model call without content or identity; the dashboard off: 404 for an administrator; on: an administrator with MFA reads aggregates by day and model, filters by date and model, sees the budget status and the text equivalent of the charts; a teacher, a student and an anonymous caller are refused; nothing per student, teacher, subject or conversation.
- [x] 9.2 Browser: Playwright MCP and the committed spec of the administrator, plus a check of the text alternative of the charts.

## 10. Phase 6: everything on, rollback and closure of stage A

- [x] 10.1 All twelve on together: the whole table of checks passes; no switch interferes with another; the chat and the material routes still behave as in the baseline.
- [x] 10.2 Rehearse the rollback of D8 on the disposable stack: the single command that recreates API and frontend without the override leaves every switch off, the revision and the data fingerprints unchanged, and the synthetic rows present.
- [x] 10.3 Rehearse each step of section 13 on the disposable stack with the same scripts (the override file, the one-switch-at-a-time order, the smoke check of each). Verify: the scripts of section 13 are the ones rehearsed, byte for byte (checksums in the report).
- [x] 10.4 Close stage A: destroy the stack (network, containers and the temporary volume that carry the label of the run), record that nothing remains, repeat the read-only state of 3.1 and compare. Verify: report `step-10-closure.md`.

## 11. Mandatory steps (stage A)

- [x] 11.1 Step N (MANDATORY): review and update existing tests: no application code changes, so no existing test changes; the new specs under `frontend/e2e/` are reviewed against `docs/frontend-standards.md`, are skipped without `E2E_REAL_BACKEND=1`, and use only synthetic data. Verify: `npm run lint` and the typecheck of the frontend pass.
- [x] 11.2 Step N+1 (MANDATORY): run the unit tests and verify the database state: capture the baseline of the disposable database before and after, run `ruff check --no-cache`, `ruff format --check` and the backend unit suite (the known local failures that pass on Linux CI are listed in the report), and create `reports/2026-12-XX-step-N+1-unit-test-and-db-verification.md` with the pattern of `docs/openspec-tasks-mandatory-steps.md`. Mark it only after the report exists.
- [x] 11.3 Step N+2 (MANDATORY - AGENT MUST EXECUTE): manual endpoint testing with curl against the disposable stack for every route of the twelve functionalities (GET, POST, PUT, DELETE, error and denied cases), documented with commands and responses, with the database state restored or the stack recreated after the destructive ones. Verify: the table of status codes of the report.
- [x] 11.4 Step N+3 (MANDATORY - AGENT MUST EXECUTE): E2E with Playwright MCP (or the CLI alternative, said in the report) and `E2E_REAL_BACKEND=1 npm run test:e2e -- real-backend` on ports 15173 and 18000 (refuse a taken port; never reuse a server on 5173); the mocked suite is not evidence for this task (lesson L79). Verify: snapshots and the run output in `reports/`.
- [x] 11.5 Step N+4 (MANDATORY): update the technical documentation: `docs/development_guide.md` (section "Verifying and activating the optional functionalities": the stack, the order of the switches with their dependencies, the override file and the one-command rollback, what the verification proved and what it did not); no change to `docs/api-spec.yml` or `docs/data-model.md` (state it). Verify: `update-docs` skill checklist.

## 12. Review and closure of stage A

- [x] 12.1 Findings: classify every defect (Blocker, Major, Minor, Question) and trace it to its capability and scenario; none is fixed here: each goes to `/opsx:update` or a new change; residual risks to `docs/technical-debt.md` and lessons to `docs/lessons-learned.md` with evidence.
- [x] 12.2 Independent adversarial review (`adversarial-review` skill, a separate subagent or clean-context session, not the implementing session), because the change handles personal data and authorisation. Verify: the report records findings, fixes and the verdict; no open blocker or major.
- [x] 12.3 Final verification of the MUST gates of `docs/base-standards.md` section 9 for what the change touches (secrets, lint, no real service, documentation), re-run after the last edit; `openspec validate experimental-activation-verification --strict` and `openspec validate --all --strict`. Verify: outputs in the final report.
- [x] 12.4 Commit and Pull Request of stage A (the reports, the specs under `frontend/e2e/`, the documentation); merge only with the owner's authorisation. The change is **not archived** until section 13 is either done or explicitly cancelled by the owner.

## 13. Stage B: activation on the owner's stack at port 5173 (NOT AUTHORISED; each task needs its own authorisation)

> Order: first the preparation 13.18 to 13.22 (B0: scripts and rehearsals, **no write to the persistent database**), then 13.1 to 13.17 in numeric order, then 13.23 (the stage B gates inherited from stage A). Real dates (D11): the aggregates show only ended weeks and only activity after the approval. Generated activity uses the substitute model (D5, option A); Gemini is used only for the real functional tests (13.6, 13.11, 13.23), under the call budget of D12.

- [ ] 13.1 Preflight, read-only: containers, revision `0019`, switches off, images, the override files in place, no `-wt` reference other than the deployment worktree, the main folder clean. Verify: output saved.
- [ ] 13.2 Verified backup (dump, roles, per-table fingerprints, SHA-256) in the two folders of the owner. Verify: checksums match; `pg_restore --list` reads it.
- [ ] 13.3 Create the 2 synthetic teachers and the 12 synthetic students (`student01..12@seed.example.com`) on the persistent database through the public API and the operator commands, only the addresses of the authorised list; credentials in a file outside the repository. Verify: counts by role and domain; no address outside the list.
- [ ] 13.4 Synthetic subjects and material, enrolments and consent of the current version. Verify: the list of subjects and accounts of the report (D6).
- [ ] 13.5 Approve the authorised synthetic students with `approve-student` (the image of `validate-cli-0019.sh`), in the groups of 4, 5 and 12 (D3, D7), never the owner's own accounts unless named. Verify: one audit row per change and no e-mail in any output.
- [ ] 13.6 Metering on, limits configured, the Gemini limits and quota decided by the owner (1.3, D12). Smoke check: one synthetic question with Gemini answers with a citation and leaves one metering row.
- [ ] 13.7 Generate the activity of the synthetic students with the temporary second API and the substitute model (13.21), then switch 1 (activity) through the override file with `--no-deps --no-build backend frontend`; smoke check; the database container and the scheduled purge unchanged.
- [ ] 13.8 Switch 2 (topics); smoke check.
- [ ] 13.9 Switch 3 (signals) and the browser-only suggestions; smoke check.
- [ ] 13.10 Switch 5 (preferences); smoke check.
- [ ] 13.11 Switches 6 and 7 (practice questions and student practice): the owner generates questions from synthetic material with Gemini; smoke check; the quality caveat TD-104 is read by the owner.
- [ ] 13.12 Switch 8 (saved practice) - needs 1.4; smoke check.
- [ ] 13.13 Switch 9 (progress) - needs 1.4; smoke check.
- [ ] 13.14 Switch 10 (adaptive recommendations) - needs 1.4; smoke check.
- [ ] 13.15 Administrator (`create-admin` with its MFA, own authorisation) and switch 12 (dashboard); smoke check.
- [ ] 13.16 State report and handover to the owner: the twelve switches on, the accounts and subjects, the credentials file location (not its content), the single rollback command, the removal procedure of the synthetic rows, and the residual risks (TD-104, TD-110, TD-111, TD-114, R-D10).
- [ ] 13.17 Rollback, only when the owner asks: recreate the two containers without the override; verify every switch off, same revision and fingerprints.
- [ ] 13.18 B0-a. Write the stage B smoke script (public API and operator commands only, synthetic accounts only, no dependency on the disposable harness): one check per switch (404 before, expected status after), a counter of Gemini calls read from the metering rows that aborts at the budget of D12, and a refusal of any address outside the list. Verify: it passes against the disposable stack of a rehearsal and its checksums are recorded.
- [ ] 13.19 B0-b. Harden `activate-switch.sh` and `rollback.sh` (stage A report, second review, m-3): `GUARD_CONTAINERS` is required, the rollback verifies that the backend and the browser-only switches are off again, and the recommendations smoke checks the page, not only the container environment. Re-run the rehearsal and refresh the checksums. Verify: 12 activations, rollback and smoke checks with 0 failures.
- [ ] 13.20 B0-c. Rehearse the whole sequence against the real compose files of the owner in the `--rehearse` mode of the windows (a restored copy and a temporary project, never the persistent database), checking the bind mounts, the env files and that the scheduled purge keeps working. Verify: the report with the preflight output and the id of every guarded container before and after.
- [ ] 13.21 B0-d. Prepare the temporary second API with the substitute model (option A of B2), modelled on `AsistenteIA-demo-data/demo_data.py`: no published port, own run, removed afterwards, the fake-backend guards of the application respected, and a written reason why it may share the persistent database. Verify: a rehearsal on the restored copy produces the expected figures and leaves no container; needs its own authorisation before it touches the persistent database.
- [ ] 13.22 B0-e. Preflight of the window: `date` against the cut-off of D11, the owner's state with `state.sh` (read-only), the containers, the revision `0019`, all switches off, the purge task. Verify: output saved; any difference stops the window.
- [ ] 13.23 Stage B gates inherited from stage A (F-3, TD-115 item 4): `main-flow.real-backend` with Gemini and a synthetic teacher and student, and the real rate-limit check, against the stack at 5173. The guard of `frontend/e2e/support/syntheticWorld.ts` refuses `:5173`: either an opt-in guarded by an explicit variable is added through `/opsx:update` and a small pull request approved by the owner, or the same checks are run with the stage B smoke script. Verify: results in the report; the choice is the owner's (D14).
