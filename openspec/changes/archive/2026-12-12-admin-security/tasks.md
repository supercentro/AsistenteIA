# Tasks

> AS-1 to AS-10 approved on 2026-12-11; PR-1 (groups 0 to 4) authorised for implementation on 2026-12-11, disposable environments only, no commit, push or PR without a further authorisation; PR-2 (groups 5 to 8) is not authorised yet. Disposable databases and fictitious data only; the owner's local stack is not touched by this change (its upgrade to `0014` is a separate authorised procedure). Delivered as two pull requests: PR-1 = groups 1 to 4, PR-2 = groups 5 to 8; every publish, merge and archive step needs its own authorisation. Read `docs/lessons-learned.md` before starting (rule of `docs/base-standards.md` section 3). TDD evidence per group: run the new tests first and record the failing run; every deviation is justified and compensated with a mutation check (`base-standards.md` section 9.2).

## 0. Branch and decisions

- [x] 0.1 Step 0: branch `feature/admin-security` from `main` (it already exists, created for planning at `68ebca6`; rebase on `main` if it moved)
- [x] 0.2 Record the owner's answers to AS-1 to AS-10 and the three open questions in `design.md`; `openspec validate admin-security --strict`

## 1. Schema and privileges (tests first)

- [x] 1.1 Failing tests: migration `0014` up and down (columns, defaults, `downgrade` leaves earlier rows unchanged), column grants per role under the real roles (application, CLI, worker, migrator), `db-verify` clean and failing when a grant is added by hand, `alembic check` clean
- [x] 1.2 Migration `0014`, ORM columns with `FetchedValue()` where needed, privilege matrix in `db_privileges.py`; update the head revision in existing assertions
- [x] 1.3 Mutation checks: grant the application role `UPDATE` on `disabled_at` or on `role`; drop a grant of the matrix; each must fail a test

## 2. Revocation and disabling in the request path (tests first)

- [x] 2.1 Failing tests: token carries `tv`; stale `tv` → 401; missing `tv` = 0; disabled account → 401 at login (generic body, equal work) and on every route; `POST /auth/logout` 204 and revokes every token of the account; other accounts unaffected; teachers and students unchanged on every existing route (parametrised over the route table); no sensitive value in captured logs
- [x] 2.2 Implement `token_version` in the token, `authenticate()`, `logout`, the disabled check; the contract change of `POST /auth/logout` in `docs/api-spec.yml`
- [x] 2.3 Mutation checks: remove the `tv` comparison; remove the disabled check; make logout not increment; each must fail a test
- [x] 2.4 Negative and extreme-input tests proportional to the change (malformed `tv`, boolean or float `tv`, huge integer, repeated logout, concurrent logouts): never a 500

## 3. Operator commands (tests first)

- [x] 3.1 Failing tests under the CLI role: `admin-reset-password`, `admin-disable`, `admin-enable`, `admin-revoke-sessions`; role `admin` only; same message for wrong role and missing account; no secret in output; password rules of `create-admin`; exit codes; the last administrator can be disabled
- [x] 3.2 Implement the commands in `cli.py` and the service layer; no change to `create-admin`, `create-teacher` or `seed`
- [x] 3.3 Mutation checks: accept a teacher in a command; print the hash; skip the revocation on reset; each must fail a test

## 4. PR-1 verification

- [x] 4.1 Step N: update affected unit and integration tests and list the assertions changed on purpose
- [x] 4.2 Step N+1: unit and integration suites against PostgreSQL + pgvector, database state, report in `reports/`
- [x] 4.3 Step N+2: curl against a real Uvicorn process started with the production arguments (disposable environment): login, logout, revoked token, disabled account, per role
- [x] 4.4 Rehearsal on a disposable restore of the owner's latest backup: `0013` → `0014` → downgrade → `0014`; grants and `db-verify` at each step
- [x] 4.5 Step N+4: `data-model.md`, `api-spec.yml`, `development_guide.md` (commands, runbook with the order of recovery commands), `technical-debt.md` (narrow TD-097 and cite PR-2), `.env.example`
- [x] 4.6 Independent adversarial review of PR-1 (authentication, authorization, personal data); no open Blocker or Major
- [x] 4.7 MUST gates of `base-standards.md` section 9 re-run after the last change: `ruff check --no-cache`, `ruff format --check`, `mypy --strict` (in a container), ESLint, Prettier, `openspec validate admin-security --strict`

## 5. Second factor backend (tests first)

- [x] 5.0 Migration `0015` with `mfa_generation`, `mfa_last_step`, `mfa_failed_count`, `mfa_locked_until` and their column grants (tests first, as group 1); see the refinement of AS-8 in `design.md`
- [x] 5.1 Failing tests: TOTP against the RFC 6238 vectors (SHA-1, window ±1, constant-time compare, malformed input); secret derivation (stable per user and generation, different per user, changes on reset, never logged); the factor settings validated at startup (`MFA_MASTER_KEY`, lifetimes, lock limits) and absent keys fail closed
- [x] 5.2 Failing tests (review of PR-1, Q-1: with `tv` missing meaning zero, an administrator token issued by PR-1 has no `amr`; an administrator token with a valid `tv` and no `amr` containing `otp` is 401, so PR-1 tokens do not survive the deployment of PR-2): login of an administrator returns the challenge and no token; verify issues the token with `amr`; challenge is not an access token and the reverse; expiry; every failure is the same 401 with equal work; unenrolled administrator gets the generic 401; teachers and students unchanged
- [x] 5.3 Failing tests: replay of an accepted code across two processes (real concurrency); lock after the limit, lock survives a restart, lock belongs to the account, success resets the counter; the factor never in logs, responses or the database
- [x] 5.4 Implement settings, TOTP, derivation, challenge, `POST /auth/mfa/verify`, replay and lock, `amr` enforcement for `admin`; contract in `docs/api-spec.yml`
- [x] 5.5 Implement `admin-mfa-enroll` and `admin-mfa-reset` (the secret is shown once, by the enroll command only; reset revokes tokens); tests under the CLI role
- [x] 5.6 Mutation checks: accept a code twice; skip the lock; accept the challenge as bearer; skip `amr` for `admin`; show the secret in a log; each must fail a test
- [x] 5.7 Route classification test still fails for an unclassified new route; administrator restrictions of `admin-role` still pass (403 on every course route after both factors)

## 6. Second factor frontend (tests first)

- [x] 6.1 Failing component and service tests: two-step sign-in, wrong code, expiry and back, no persistence, other roles unchanged, i18n strings, accessibility of the code field, logout calls the backend and clears the session on failure
- [x] 6.2 Implement the second step, the service calls and the logout call; strings only in the i18n location; types without `any`
- [x] 6.3 Playwright Test (committed, `npm run test:e2e`): administrator two-step sign-in with a code computed from a test key, wrong code, reaching the dashboard route and a 403 course route

## 7. PR-2 verification

- [x] 7.1 Step N: update affected tests and list the assertions changed on purpose
- [x] 7.2 Step N+1: unit, integration and frontend suites, database state, report in `reports/`
- [x] 7.3 Step N+2: curl against a real Uvicorn process: both factors, replay, lock, expiry, revoked token, teacher and student per role
- [x] 7.4 Step N+3: Playwright MCP run by the agent in a disposable environment; the E2E suite never uses the owner's ports (`owner-stack-ports-and-frontend-tests`)
- [x] 7.5 Step N+4: `api-spec.yml`, `data-model.md`, `development_guide.md` (enrollment runbook, key rotation = re-enrollment, clock note), `backend-standards.md` and `frontend-standards.md` if their rules change, `.env.example`
- [x] 7.6 Independent adversarial review of PR-2 (authentication, secrets, personal data); no open Blocker or Major
- [x] 7.7 Dependency scan (`pip-audit`, `npm audit`) and lock files committed if a dependency was accepted
- [x] 7.8 MUST gates of `base-standards.md` section 9 re-run after the last change; traceability of status codes, limits and field rules across `api-spec.yml`, the specs, the tests and the implementation

## 8. Closure

- [x] 8.1 `docs/technical-debt.md`: close or narrow TD-097 with a link to this change; register the residual risks listed in `design.md`; `docs/lessons-learned.md` for review findings
- [x] 8.2 With the owner's approval: sync the delta specs and archive (`/opsx:sync`, `/opsx:archive`); `prompts.md` only with explicit approval
- [x] 8.3 Separate, owner-authorised procedure (not part of this change): controlled upgrade of the local stack to `0014` with backup and rehearsal; no real administrator is enabled in production until TD-097 is closed and the deployment is authorised *(done outside this change and marked on 2026-12-17: the rehearsal on a restore of the owner's backup, up to `0015` with a downgrade to `0014` and a new upgrade, is in `reports/pr2-verification.md`; the local database was already at `0015` at the preflight of 2026-12-13 (`operator-audit-and-cli-guard`, `reports/2026-12-13-local-upgrade.md`) and is at `0018` today. The record of the window that took the live database from `0009` to `0015` is not in this repository. No administrator account exists: TD-097 is resolved and creating one still needs the owner's authorisation.)*
