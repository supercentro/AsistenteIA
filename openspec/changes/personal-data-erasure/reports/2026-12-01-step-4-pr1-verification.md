# Pull Request 1 (consent withdrawal): verification

- Change: personal-data-erasure. Branch `feature/personal-data-erasure` from `origin/main` `4f56604`, nothing committed.
- Data: fictitious only; disposable PostgreSQL 15 + pgvector containers and a disposable API; no persistent database, no Gemini call, no experimental switch turned on.
- **Status: complete.** `mypy --strict` could not run on the author's host and was confirmed by CI (section below).
- History: a first run of this verification was stopped by Claude Code for lack of memory; it was resumed on request of the owner and run one step at a time. Every own container, network, server and env file was removed afterwards.

## Failing runs before the implementation (tasks 1.1, 2.1)

| Command | Result |
|---|---|
| `pytest` on the three new integration files and the updated privilege, migration, profile and commit-failure tests | 33 failed, 136 passed |
| `vitest run src/pages/AccountPage.test.tsx` | 21 failed, 1 passed |
| Tests for the review findings of the account page (`vitest`) | 6 failed, 20 passed |
| Test that an acceptance is logged only after the commit (`pytest`) | 1 failed, 6 passed |

## Results per check (final code)

| Check | Result |
|---|---|
| Backend full suite (`-m "not role_bound and not realmodel"`), disposable cluster | **PASS**: 3268 passed, 11 skipped (need git metadata), 2 xfailed (baseline before the change: 3243 passed). Database state: the disposable test database had no application tables afterwards |
| CI privilege gate on two fresh clusters (bootstrap, migrate `0010`, `db-verify`, `alembic check`, drift self-check, unit, role-bound, roles mode) | **PASS**: all steps exit 0; 148, 457 and 540 passed |
| `ruff check --no-cache`, `ruff format --check` (app, tests) | **PASS** (353 files formatted) |
| `mypy --strict` | local: **BLOCKED** (Application Control); **CI: PASS**, 335 source files |
| Frontend: ESLint, `tsc`, Prettier, build, `check:api-types` (earlier), `vitest --coverage` | **PASS**: 837 passed, 1 skipped, 97.7 % lines |
| Playwright Test (committed, mocked API, isolated port) | **PASS**: 43 passed, 9 skipped (need a real backend) |
| Mutation checks (4.2) | **PASS**: 9 of 9 killed (below) |
| Real server, production arguments, `curl` (5.1) | **PASS** (below) |
| Playwright MCP on a disposable stack (6.2) | **PASS** (below) |
| `openspec validate personal-data-erasure --strict`, `validate --all` | **PASS** (32 of 32) |
| Previous release against a database at `0010` (1.2) | **PASS** as described below |
| Independent review of the code | see below |

## Mutation checks (task 4.2)

A throwaway copy of `backend/` and `docs/` was mutated one guard at a time; the copy's unmutated baseline has 2 failures of its own (two tests read the frontend, which the copy does not contain), so only other failures count. The worktree was never changed.

| Mutation | Tests that fail |
|---|---|
| M1 withdrawal keeps the accepted version | 6+ (service, profile, repeat, isolation, chat) |
| M2 validity decided by the acceptance date (the wording of `backend-standards.md`) | 6+ (chat never reaches the provider, recheck, storing, rag unit) |
| M3 no re-check before the provider call | `test_a_withdrawal_before_the_provider_call_stops_it` |
| M4 turn stored without the shared lock | 4 (lock ordering, storing waits for the withdrawal) |
| M5 consent write without the lock | 3 |
| M6 re-accept keeps the withdrawal columns | 2 + the mixed-writes test |
| M7 chat skips the consent phase | `test_a_withdrawal_before_the_provider_call_stops_it` |
| M8 withdrawal never committed | `test_a_refused_commit_is_an_error_stores_nothing_and_logs_no_withdrawal` |
| M9 withdraw without authentication | 16 |

## Real server and `curl` (task 5.1)

A real Uvicorn (production arguments, application database role, fake model and embedder) on a disposable cluster, published on `127.0.0.1:8611` only; fictitious accounts. Results:

- withdraw without token and with an invalid token: **401**; withdrawing without ever accepting: **200**, nothing changes;
- Ana accepts (200), asks (200); withdraws with an extra `user_id` query parameter (ignored; **200**, only her row changed, Bea's stayed); repeats (**200**, same time); asks again: **403 `CONSENT_REQUIRED`**; her conversations are still listed (200, reading remains by design); Bea's chat is unaffected (200); `PUT` on the path: 405;
- Ana accepts again (200, withdrawal cleared) and both delete their history (204);
- database before and after: consent columns as expected at each step; all seeded rows removed at the end; server log has the lines `consent recorded` and `consent withdrawn` with the account id only, no 5xx, and no email, password or token.

## Browser walkthrough (task 6.2)

Playwright MCP against the disposable API (page on `localhost:5611`): sign in, "Mi cuenta" shows the recorded version; the confirmation shows the approved text; confirming shows the success message; going to "Asignaturas" holds the student at `/consent` with the withdrawal wording; accepting again returns to `/subjects`; no console errors. A full page reload ends the session (the token is in memory; existing behaviour). Server and browser were closed, port 5611 freed.

## Previous release against a database at `0010` (task 1.2)

Code of `origin/main` against a disposable cluster migrated by this branch, with a fictitious student who had accepted and withdrawn: sign-in 200, `consent_version = None`, chat **403** (fail-closed, as B2 intends). Its `db-migrate` fails (`CommandError`) and its `db-verify` reports the extra column privileges; after `db-migrate --downgrade 0009` with the new code its `db-migrate` succeeds and the chat is still 403; its `db-verify` still ended with only `[databases]` findings from the other databases of that test cluster (inferred). Compose behaviour was not run; the restore statement of the operations guide was not rehearsed.

## Independent reviews

Planning (task 0.3): see `2026-11-30-e3-e4-e9-review.md`.

Code, first review (reading only): **FAIL**, no Blocker; Majors M1 (accept-again bounce, fixed with two tests) and M2 (no evidence in the change folder); minors fixed: acceptance logged after the commit, copy for a held student and a teacher, focus, confirm disabled state, unknown outcome of the history deletion.

Code, second review (new reviewer, reading only, before this report was written): **FAIL on one Major only: M2, the evidence was missing from the artifacts.** It confirmed that every earlier fix resolves its finding and found no Blocker or Major in code or contract; no deadlock path. This report is the fix of that Major; **the report itself has not been read again by a reviewer.** Its minors:

| Finding | State |
|---|---|
| Student copy said a held student cannot "see" subjects and conversations, but the gate is in the interface and `GET /conversations` still answers | copy reworded ("la aplicación no mostrará…"); owner's provisional approval covers adjustments for coherence; confirm in 2.4 |
| Teacher strings are reachable only for a teacher who holds a version (the interface never asks teachers) | kept (the API allows it); TD-084(e) |
| Withdrawal between the last check and the provider call is not seen by that call | already TD-084(d) |
| `has_current_consent` docstring was out of date | fixed |
| `mypy --strict` not run locally | confirmed by CI (see below) |
| Every 503 of `DELETE` is shown as "outcome unknown" | decided by the owner: stays as is |
| `docs/backend-standards.md` defines chat consent by `consent_accepted_at`; `readme.md` §3–4 lack the columns and the operation; legal placeholder still lists withdrawal | reported, not edited (not authorised); TD-084(f) |

Code, third review (new reviewer, reading only, task 7.2, 2026-12-02): **PASS WITH GAPS**, no Blocker or Major. It read this report against `tasks.md`, the specs, `docs/technical-debt.md`, the strings and the guards in code (M1 to M8 traced to lines; M9, authentication, not traced), found no overstatement and no file that must not be committed (no ledger, no `.env`, no token pattern). Gaps noted: the mutation runs happened on a throwaway copy, so their results rest on this report and cannot be re-checked from the repository; `mypy --strict` still has to be recorded from CI.

**Owner decision of 2026-12-02:** the final Spanish copy of the withdrawal is approved (task 2.4); commit, push and Pull Request 1 are authorised; updating `backend-standards.md` and `readme.md` and the specific handling of 503 stay pending (not in scope).

## CI of Pull Request 43 (commit `be2f91f`, 2026-12-02)

Both runs (push and pull request) finished green.

| Job | Result |
|---|---|
| backend | **PASS** (9m42s and 10m08s): ruff, `mypy --strict` "Success: no issues found in 335 source files", unit 2223 passed (23 deselected, 2 xfailed), integration 1220 passed |
| privileges | **PASS** (4m19s and 7m39s) |
| frontend | **PASS** (2m41s and 2m36s) |

`mypy --strict` is therefore confirmed in CI (it was BLOCKED only on the author's host). Task 7.3 is closed with: the local gates of this report after the last code change, the CI results above, and `openspec validate --all`.

**Owner decision of 2026-12-02:** a 503 on the withdrawal stays "outcome unknown" (the interface never assumes it failed); nothing to change.

## Still open

1. Decisions pending of the owner: `backend-standards.md` and `readme.md`.
3. Residual risks TD-084 (a to f) and TD-072 (statistics do not filter by consent) stay open.
4. Production-style rehearsal of the restore statement and of the Compose upgrade is not done.
