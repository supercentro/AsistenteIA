# Pull Request 2 (account deletion): verification

- Change: personal-data-erasure. Branch `feature/personal-data-erasure-deletion` from `origin/main` `051e4f8` (Pull Request 1 merged as #43). Nothing committed.
- Data: fictitious only; disposable PostgreSQL 15 + pgvector containers and a disposable API on `127.0.0.1:8611`; no persistent database, no Gemini call, no experimental switch turned on, no migration run on a persistent database.
- Owner decisions of 2026-12-02 applied: password required, limit of five attempts per minute per account, 409 for a teacher with subjects, E3 (`DELETE` on `users` for the API role) and E9 (three CLI grants removed).
- **Status: implemented and verified locally; independently reviewed (PASS WITH GAPS, gaps fixed); the Spanish copy is approved by the owner (2026-12-02, in the owner's message); only CI (`mypy --strict`) is pending.**

## What was built

- Backend: `DELETE /api/v1/users/me` with `{"password"}` (1 to 128 characters); `AccountDeleteRequest`, `AccountService`, `UserRepository.delete_by_id` (the only place a user is deleted) and `is_registered`; `PasswordConfirmationFailedError` (403 `PASSWORD_CONFIRMATION_FAILED`); `ACCOUNT_DELETE_RATE_LIMIT` (default `5/minute`, validated like the other limits, documented in `.env.example`), keyed by the account id and counted after the body is validated; 409 from the subject foreign key of the delete itself; explicit commit before the answer and the log line `account deleted id=<uuid>` only afterwards.
- Races: subject creation for a deleted teacher answers 401; the chat read phase checks the account before reporting a missing enrolment or conversation (401); consent writes and the chat persist step were already serialised in Pull Request 1.
- Privileges: `DELETE` on `users` for the API role; the three unused CLI grants removed (TD-058 resolved in this Pull Request).
- Frontend: "Eliminar la cuenta" section (password field, not kept after sending), session end with the new reason `account-deleted`, notice on the sign-in screen, no return to the account page, policy draft updated.
- Docs: `api-spec.yml`, `data-model.md`, `development_guide.md` (grants, backups, restore), `technical-debt.md` (new TD-085, updates on TD-029, TD-039, TD-052, TD-058, TD-064), roadmap.

## Failing runs before the implementation (tasks 8.1, 8.6)

| Command | Result |
|---|---|
| `pytest tests/integration/test_account_deletion.py` (new, 28 tests) | 28 failed (405 `METHOD_NOT_ALLOWED`) |
| `pytest` privilege matrix and inventory unit tests after removing the CLI exemptions and adding the delete expectations | 3 failed, 29 passed |
| `pytest tests/integration/test_account_deletion_races.py` (11 tests, before mapping the races) | 4 failed (subject creation 500, chat 403/404 instead of 401), 7 passed |
| `vitest run src/pages/AccountDeletion.test.tsx` | suite failed to load (copy missing) |

## Results per check (final code)

| Check | Result |
|---|---|
| Backend full suite (`-m "not role_bound and not realmodel"`), disposable cluster | **PASS**: 3329 passed, 11 skipped (need git metadata), 2 xfailed (Pull Request 1 baseline: 3268); run again after the review fixes |
| CI privilege gate on two fresh clusters (bootstrap, migrate, `db-verify`, `alembic check`, drift self-check, unit, role-bound, roles mode) | **PASS**: 149, 460 and 540 passed. First two attempts found real problems that were fixed: a method named `exists` the inventory could not resolve, a denied-operation scenario for `DELETE FROM users` that is now granted, the route-coverage guard, and counts in my role-bound scenario shared with other scenarios |
| `ruff check --no-cache`, `ruff format --check` | **PASS** |
| `mypy --strict app tests` | first CI run **FAILED**: one typing error in `tests/integration/test_account_deletion.py` (a tuple reassigned with another length), which the local checks had not run. Fixed (a list). **PASS** afterwards in the disposable test container (342 files; the host blocks the launcher, the container does not) and in CI (see below) |
| Frontend: ESLint, `tsc`, Prettier, `check:api-types`, build | **PASS** |
| Frontend `vitest --coverage` | **PASS**: 857 passed, 1 skipped, 97.5 % lines (after the review fixes) |
| Playwright Test (committed, mocked API, isolated port) | **PASS**: 44 passed, 9 skipped (new: deletion by keyboard at 320 px with a wrong password first) |
| Mutation checks | **PASS**: 12 of 12 killed (below) |
| Real server, production arguments, `curl` with a body | **PASS** (below) |
| Playwright MCP on the disposable stack | **PASS** (below) |
| `openspec validate personal-data-erasure --strict` and `validate --all` | **PASS** |

## Mutation checks (throwaway copy; the worktree was never mutated)

| Mutation | Tests that fail |
|---|---|
| D1 the password is not checked | 6 |
| D2 the delete is not scoped to the account | 17 |
| D3 no limit on the attempts | 2 |
| D4 a teacher with subjects is not mapped to 409 | 2 |
| D5 zero rows is not answered 401 | 16 |
| D6 the deletion is not committed explicitly | 1 (refused-commit test) |
| D7 the deletion is logged before the commit | 1 |
| D8 the limit is per address, not per account | 4 |
| D9 subject creation for a deleted teacher is not mapped | 2 |
| D10 a deleted account is reported as a missing enrolment | 2 |
| D11 a wrong password answers 401 (ends the session) | 6 |
| D12 the API role has no `DELETE` on `users` | 2 |

The syntax-tree guard (`tests/unit/test_user_delete_guard.py`) has its own mutation cases (session delete, `query(User)` chain, `DELETE FROM users`, `TRUNCATE`, a second `delete(User)`), and `tests/integration/test_user_references.py` fails when a table gains a reference to `users` without a stated rule (task 8.4).

## Real server and `curl` (task 8.5)

A real Uvicorn (production arguments, application database role, defaults of the limits) on a disposable cluster, `127.0.0.1:8611` only, fictitious accounts. A body on `DELETE` reaches the handler through the real server.

- no token or an invalid token: **401**; no body: **422**; empty password, 129 characters, a number: **422** (the value is not echoed); wrong password: **403 `PASSWORD_CONFIRMATION_FAILED`** and the token keeps working;
- a teacher who owns a subject: **409**, nothing changed; a student with a conversation and sources deletes: **204**, with foreign identifiers in the query and the body ignored; users 4 to 3, enrolments 2 to 1, conversations 2 to 1, messages 4 to 2, sources 2 to 1; subjects, documents and chunks unchanged; the other student's data intact;
- the old token: **401**, also to delete again; five wrong attempts answer 403 and the sixth **429 with `Retry-After`** (50); the right password does not bypass it; another account is not limited and deletes (204);
- the same email registers again: **201**, no consent, no enrolment, no conversation;
- server log: only `account deleted id=<uuid>`; no email, password, token or hash; no 5xx; database restored at the end and every own container, network, process and environment file removed.

## Browser walkthrough (task 8.8)

Playwright MCP against the disposable API (page on `localhost:5611`): a student held at the consent screen reaches "Mi cuenta" and "Eliminar la cuenta" (it is not blocked by missing consent); the confirmation shows the text and a disabled button until a password is typed; a wrong password shows "La contraseña no es correcta. La cuenta no se eliminó." and the field is emptied; the right one ends the session and the sign-in screen says the account was deleted; signing in with it fails ("Correo o contraseña incorrectos"). The only console entries are the expected 403 of the wrong attempt and the `[api] DELETE /api/v1/users/me -> 403` line, which carries no password or query. Server and browser closed, port 5611 freed.

## Independent review of the code (task 8.9, new reviewer, reading only)

Verdict **PASS WITH GAPS**: no Blocker or Major. The reviewer traced the twelve guards of the mutation table in the code, found no path by which a request identifier reaches the delete, the race answers and the transaction order sound, the privileges consistent and no data left behind in the three tables that refer to `users`. It ran nothing, so test counts and mutation results are this report's own.

| Finding | Severity | State |
|---|---|---|
| Stale statements "`DELETE /users/me` is not implemented" in the development guide, TD-064 and the roadmap | Minor | fixed |
| The syntax-tree tripwire missed `sqlalchemy.delete(User)`, `User.__table__.delete()` and `DELETE FROM ONLY users`; its `TRUNCATE` rule matched any text | Minor | fixed: both spellings are counted, `ONLY` and `TRUNCATE users` are matched, harmless text is not; cases added |
| After a refusal the focus stayed on the page body (the field is disabled while sending) | Minor | fixed: the focus returns to the password field; test added |
| A retry after a lost answer, or the second of two deletions at once, is answered 401 and the interface says the session expired | Minor (question) | accepted, recorded in TD-085 (j) |
| With N server processes the limit is 5N per minute | Question | recorded in TD-085 (c); a shared store is out of scope |
| Other writes of a deleted student were not traced one by one | Question | the foreign keys are pinned by `test_user_references.py` and the races of consent, subject creation, enrolment and chat are tested |

The fixes were verified again by the complete local run above. A third reviewer (reading only, 2026-12-02) read this report against the repository: **PASS WITH GAPS**, no Blocker or Major; its four documentation minors (stale TD-003 and TD-039 statements, the approval recorded as pending, the status line) are fixed. The mutation counts remain this report's own, as that reviewer ran nothing.

## Residual risks (TD-085, new; TD-084 and TD-072 stay open)

The API role can delete any account that owns no subject (the guards are code); the confirmation does not protect against a stolen token plus the password; the limit is per account, in memory and per process; backups, dead tuples and the write-ahead log are not rewritten and a restore resurrects accounts; the consent evidence is deleted with the account; what was sent to the provider is not recalled; a teacher with subjects needs help; a body on `DELETE` is dropped by some clients and proxies; legal placeholders remain.

## Pending

1. CI of the Pull Request after the fix of the typing error.
2. The Compose upgrade and the restore statement were not rehearsed; `0010`-style migrations are not involved, but the grants must be applied by `db-migrate` before this code takes traffic on any persistent database (separate authorisation and verified backup).
