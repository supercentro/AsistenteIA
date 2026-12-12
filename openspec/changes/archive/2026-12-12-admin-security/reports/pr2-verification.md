# admin-security PR-2 verification report (2026-12-12, uncommitted)

Scope: TOTP second factor, 15-minute administrator token, frontend two-step sign-in and sign-out revocation.

## Evidence (final run, disposable PostgreSQL 15 + pgvector containers; nothing persistent touched)
- Unit 2606 passed; integration (not role_bound) 1559 passed; role-bound (restricted roles) 476 passed.
- mypy --strict app tests, ruff check --no-cache, ruff format --check: clean. alembic check on the restored backup: no drift.
- Frontend (isolated container copy): typecheck, lint, prettier, check:api-types clean; vitest 973 passed (1 skipped).
- Playwright Test, full mocked suite: 53 passed, 11 skipped (real-backend specs), including admin-mfa and admin-home.
- Playwright MCP against a disposable real stack (Uvicorn production arguments, PostgreSQL, Vite, ports 28001/25174): wrong code
  shows the generic Spanish error, a correct TOTP code reaches /admin, storage/cookies/URL empty, reload ends the session; the
  only console error is the expected 401 of the wrong code.
- curl against real Uvicorn (`--no-proxy-headers`): challenge body, wrong password 401, challenge as bearer 401, wrong code 401
  generic body, correct code 200 with expires_in 900, admin 200 on /users/me and 403 on /subjects and /conversations, replay 401,
  logout 204 then 401, teacher signs in without challenge (3600 s), lock after the fifth wrong code (correct code refused),
  forged challenge 401, missing code 422, oversize and control characters 422. Server log: no secret, token, password or email of
  the code step; only account ids.
- Rehearsal on a disposable restore of the owner's backup (0009, 34 users, read-only mount): up to 0015, columns and defaults
  correct, data fingerprint equal to the baseline, downgrade to 0014 (no mfa columns), re-upgrade, fingerprint equal each time.
- pip-audit (test image): 34 findings in `filelock` and `orjson`; no dependency or lock file changed by this change, so they are
  not introduced here. npm audit --omit=dev: 0; full: 7 low (dev tooling). No lock file changed.
- openspec validate admin-security --strict: valid.

## TDD deviation
PR-2 code was written before its tests (no RED runs). Compensated with mutation checks, each failing a test:
replay (P1), no lock with both guards removed (P2), service-only lock check removed (P2b, killed by the new
`test_a_locked_account_does_not_compute_the_code_at_all`), challenge as bearer (P3), no amr check (P4), code logged (P5), wider
window (P6), reset without revocation (P8), enrolling an enrolled admin (P9), reused secret after reset (P10), failures not
counted (P11), lifetime not applied (P12), challenge survives revocation (P13), APP writes the generation (P14), CLI writes the
last step (P15), unenrolled administrator gets a challenge (P16).

## Independent adversarial review: PASS WITH GAPS (no Blocker, no Major)
Fixed: `decode_access_token` (ignored `amr`) removed, tests use `decode_access_claims`; `matching_step` keeps the latest step;
login mutation reset after the challenge is stored; pasted codes with spaces accepted; unit-level test for the locked account.
Registered in TD-101: lock timing difference, key mismatch between CLI and API, no notice when the logout call fails.
Open question for the owner: the delta spec of `admin-account-security` does not say that `admin-revoke-sessions` also clears the
factor lock (the development guide does); not edited because spec edits were not authorised.

## main CI failure at af155df
Backend job: `test_pdf_wrapper::test_a_breach_also_kills_the_processes_the_child_started` raised `ProcessLookupError` reading
`/proc/<pid>/stat` (1 failed, 2578 passed). The file is unchanged since document-ingestion and the same code passed in the PR run:
independent of admin-security. Registered as TD-102.

## Remaining
Owner-authorised steps: commit/push/PR, controlled upgrade of the local stack to 0014 and 0015 (task 8.3), sync and archive (8.2).
