# Tasks

Implementation is not authorised: nothing below starts without the owner's explicit order (and decision 7 of `design.md` confirmed).

## 0. Setup (MANDATORY - FIRST STEP)

- [ ] 0.1 Create `feature/operator-audit-and-cli-guard` from `main`; verify with `git branch --show-current`

## 1. PR-1: command logging (TDD)

- [ ] 1.1 Write failing tests that run `python -m app.cli` as a process and assert one stderr line per writing command and per refusal, no email, hash, secret or URL, and unchanged stdout; record the failing run
- [ ] 1.2 Configure the CLI logger and log every writing command and refusal; tests of 1.1 pass; fix the tests that force the level with `caplog.at_level`

## 2. PR-2: schema and guards (TDD)

- [ ] 2.1 Failing role-bound tests: every scenario of both spec deltas, including direct statements with the CLI role and every attempt on the audit; record the failing run
- [ ] 2.2 Alembic migration `0016` with downgrade and the model; `alembic check` without drift; upgrade, downgrade and upgrade on a disposable database
- [ ] 2.3 Declare the guard objects and install them in `db-grants` atomically; role-bound tests of 2.1 pass; `db-grants` run twice is idempotent
- [ ] 2.4 Extend `db-verify` with the allowlist; failing-first tests for missing, disabled, altered, extra and wrong-table objects
- [ ] 2.5 Failing-first tests and implementation of `db-audit-purge` (migrator only, 365 days, own record), before the audit is used on any persistent database
- [ ] 2.6 Mutation checks: removing each guard condition and each audit trigger makes a test fail

## 3. Review and update existing unit tests (MANDATORY)

- [ ] 3.1 Update matrix, inventory and verifier tests; list the changed tests and why

## 4. Unit tests and database state (MANDATORY)

- [ ] 4.1 Run targeted and full suites, role-bound mode included, on disposable databases with before and after state; report `reports/YYYY-MM-DD-step-N+1-unit-test-and-db-verification.md`

## 5. Manual verification (MANDATORY - AGENT MUST EXECUTE)

- [ ] 5.1 On a disposable stack run every operator command under the CLI role, try the denied statements with `psql`, read the records as the migrator, and `curl` sign-in, `/users/me` and logout; restore or discard the data; write the report
- [ ] 5.2 Record that Playwright is not applicable (no user-facing or HTTP change)

## 6. Documentation (MANDATORY)

- [ ] 6.1 Update `docs/data-model.md`, `docs/development_guide.md` (upgrade steps, how to read the audit, the purge at least every 90 days) and TD-100 in `docs/technical-debt.md`; verify `docs/api-spec.yml` is unchanged

## 7. Review and gates

- [ ] 7.1 Independent `adversarial-review` with no open blocker or major
- [ ] 7.2 All MUST gates of `docs/base-standards.md` section 9 re-run after the last change; `openspec validate operator-audit-and-cli-guard --strict`

## Workflow follow-up

- Commit, push, Pull Request, merge, upgrade of the local stack, sync and archive each need the owner's explicit authorisation.
