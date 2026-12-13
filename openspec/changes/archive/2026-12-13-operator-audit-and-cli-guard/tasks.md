# Tasks

The owner authorised PR-1 (section 1) on 2026-12-12; section 2 (PR-2) on the same day, on disposable databases only and without merge.

## 0. Setup (MANDATORY - FIRST STEP)

- [x] 0.1 Create `feature/operator-audit-and-cli-guard` from `main`; verify with `git branch --show-current`

## 1. PR-1: command logging (TDD)

- [x] 1.1 Write failing tests that run `python -m app.cli` as a process and assert one stderr line per writing command and per refusal, no email, hash, secret or URL, and unchanged stdout; record the failing run
- [x] 1.2 Configure the CLI logger and log every writing command and refusal; tests of 1.1 pass; fix the tests that force the level with `caplog.at_level`

## 2. PR-2: schema and guards (TDD)

- [x] 2.1 Failing role-bound tests: every scenario of both spec deltas, including direct statements with the CLI role and every attempt on the audit; record the failing run
- [x] 2.2 Alembic migration `0016` with downgrade and the model; `alembic check` without drift; upgrade, downgrade and upgrade on a disposable database
- [x] 2.3 Declare the guard objects and install them in `db-grants` atomically; role-bound tests of 2.1 pass; `db-grants` run twice is idempotent
- [x] 2.4 Extend `db-verify` with the allowlist; failing-first tests for missing, disabled, altered, extra and wrong-table objects
- [x] 2.5 Failing-first tests and implementation of `db-audit-purge` (migrator only, 365 days, own record), before the audit is used on any persistent database
- [x] 2.6 Mutation checks: removing each guard condition and each audit trigger makes a test fail

## 3. Review and update existing unit tests (MANDATORY)

- [x] 3.1 Update matrix, inventory and verifier tests; list the changed tests and why

## 4. Unit tests and database state (MANDATORY)

- [x] 4.1 Run targeted and full suites, role-bound mode included, on disposable databases with before and after state; report `reports/YYYY-MM-DD-step-N+1-unit-test-and-db-verification.md`

## 5. Manual verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 5.1 On a disposable stack run every operator command under the CLI role, try the denied statements with `psql`, read the records as the migrator, and `curl` sign-in, `/users/me` and logout; restore or discard the data; write the report
- [x] 5.2 Record that Playwright is not applicable (no user-facing or HTTP change)

## 6. Documentation (MANDATORY)

- [x] 6.1 Update `docs/data-model.md`, `docs/development_guide.md` (upgrade steps, how to read the audit, the purge at least every 90 days) and TD-100 in `docs/technical-debt.md`; verify `docs/api-spec.yml` is unchanged

## 7. Review and gates

- [x] 7.1 Independent `adversarial-review` with no open blocker or major
- [x] 7.2 All MUST gates of `docs/base-standards.md` section 9 re-run after the last change; `openspec validate operator-audit-and-cli-guard --strict`

## Workflow follow-up

- Commit, push, Pull Request, merge, upgrade of the local stack, sync and archive each need the owner's explicit authorisation.

State on 2026-12-13 (not tasks of this change):

- Done with authorisation: both Pull Requests, the upgrade of the local stack and its documentation (#91).
- Checked by the owner: sign-in with an existing account and access to a subject, PASS.
- Open: the weekly `db-audit-purge` by hand (first by 2026-12-20; `reports/2026-12-13-weekly-purge-proposal.md`);
  TD-100, open and High. Specs synced and change archived on 2026-12-13.
