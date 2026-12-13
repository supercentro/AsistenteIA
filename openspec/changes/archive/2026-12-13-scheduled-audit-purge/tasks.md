# Tasks

The owner authorised preparing, implementing and validating on 2026-12-13, without activating any scheduled task and
without operations on the persistent database.

## 0. Setup (MANDATORY - FIRST STEP)

- [x] 0.1 Create `feature/scheduled-audit-purge` from `main`

## 1. Runner (TDD)

- [x] 1.1 Failing tests of every scenario of the delta for the runner; record the failing run
- [x] 1.2 Implement `backend/ops/audit_purge_runner.py`; tests pass; mutation check of the guards

## 2. Registration script

- [x] 2.1 `backend/ops/register-audit-purge-task.ps1`: dry run by default, `-Register`, `-Unregister`
- [x] 2.2 Verify dry run and registration on a copy that cannot register; no task exists afterwards

## 3. Review and update existing unit tests (MANDATORY)

- [x] 3.1 Review the existing tests: none needed changes; one test file added for the new runner

## 4. Unit tests and database state (MANDATORY)

- [x] 4.1 Full unit suite, lint and types; persistent database untouched; report

## 5. Manual verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 5.1 Disposable Compose project: real purge with expired and recent records, database stopped, image missing,
  wrong credential; no other service started; remove everything; report
- [x] 5.2 Record that curl and Playwright are not applicable (no HTTP or user interface change)

## 6. Documentation (MANDATORY)

- [x] 6.1 `docs/development_guide.md` and TD-100; `docs/api-spec.yml` and `docs/data-model.md` unchanged

## 7. Review and gates

- [x] 7.1 Independent `adversarial-review` with no open blocker or major
- [x] 7.2 MUST gates re-run after the last change; `openspec validate scheduled-audit-purge --strict`

## Workflow follow-up

- Commit, push, Pull Request, merge, registration of the task, sync and archive each need the owner's authorisation.

State on 2026-12-13 (not tasks of this change): merged (#96); the task registered and run once with the owner's
authorisation (`reports/2026-12-13-activation.md`); specs synced and change archived.
