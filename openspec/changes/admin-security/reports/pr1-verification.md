# admin-security PR-1: verification report (2026-12-11)

Scope: token_version revocation, disabled accounts, POST /auth/logout, four operator commands, migration 0014.
All runs in disposable containers (pgvector 0.8.7-pg15). Nothing committed; the owner's stack was not touched.

## Results
- Baseline unit suite before changes: 2549 passed. After: 2698 passed, 11 skipped, 2 xfailed.
- Full integration (not role_bound / realmodel): 1496 passed (run before the review fixes below).
- Role-bound suite: 474 passed, 1 failed (route-coverage test, fixed afterwards; the touched files then ran 12/12 green).
- ruff check --no-cache, ruff format --check, mypy --strict (406 files): clean after the last edit.
- openspec validate admin-security --strict: valid.
- TDD: RED runs recorded before implementation (35 integration + 3 unit + collection error failed). Deviation: the role-bound file was not run red first (cluster setup); compensated by mutations M6-M8.
- Mutations M1-M12 (tv comparison, disabled checks, logout increment, bool tv, app/CLI grants, reset/disable revocation, hash printing, role guards): each makes a test fail. M9 alone survives by design (double role guard); M9b removing both fails 4 tests.

## Real Uvicorn (production args, disposable DB, fake backends, APP_ENV=test)
Login/me 200; logout 204 then 401 for all of that account's tokens; second logout 401; other accounts unaffected;
disabled login body identical to wrong password and unknown email; enable does not revive old tokens;
revoke-sessions and reset-password invalidate tokens; CLI on a teacher or missing email gives one identical refusal.
Server log: no tracebacks, no passwords/hashes/tokens.

## Migration rehearsal (restore of the owner's 0009 backup, 34 users)
0009 -> 0014 -> downgrade 0013 -> 0014: all 34 accounts token_version=0, none disabled; alembic check: no drift;
data fingerprints of the 11 original tables identical to the backup after upgrade, downgrade and re-upgrade.

## Independent adversarial review: PASS WITH GAPS (0 blockers, 0 majors)
M-1 per-route test: fixed (test_a_revoked_or_disabled_account_is_refused_on_every_guarded_route).
M-2 lost-update assertion: fixed (version == number of accepted logouts).
M-3 role-bound tests: run, green (see above).
M-4 CLI role row-unrestricted: TD-100. M-5 audit: command name and id now logged (test added). M-6 none needed.
M-7 downgrade resets counters: documented in the runbook and TD-100. Q-1: PR-2 test added to task 5.2.

## Not done / residual
- Roles-mode (--least-privilege) and privilege_gate.sh were not run locally: they need the gate script's bootstrapped cluster; CI covers them.
- Full integration suite and unit suite were not re-run after the final small edits (CLI log line, coverage test); only touched files and lint/types were.
- check:api-types and frontend lint/tests not run (only the generated types file changed).
- db-verify not run as an explicit gate.
- Until PR-2: admins keep the 60-minute token and the UI sign-out does not call /auth/logout (TD-097 stays open).

## Final re-run after the last change (2026-12-12, fresh disposable containers)
- ruff check --no-cache, ruff format --check, mypy --strict: clean.
- Unit: 2568 passed, 11 skipped, 2 xfailed. Integration (not role_bound/realmodel): 1527 passed. Role-bound: 475 passed (includes db-verify and grants scenarios).
- Frontend in an isolated copy: npm ci, check:api-types, typecheck, lint, format:check and vitest all OK.
- openspec validate admin-security --strict: valid.
- Still not run locally: roles-mode (--least-privilege) and privilege_gate.sh; left to CI.
