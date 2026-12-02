# Tasks

Report files go in `reports/` with the pattern of `docs/openspec-tasks-mandatory-steps.md`
(`YYYY-MM-DD-step-<n>-<subject>.md`). Only disposable databases and fictitious data are used.

## 0. Setup: feature branch (MANDATORY - FIRST STEP) and approval

- [x] 0.1 Record the owner's decisions E1 to E11 and the authorisation of contract, migration and privilege changes in `reports/`; update the artifacts to match them
- [x] 0.2 Create and verify branch `feature/personal-data-erasure` from the current `origin/main`
- [x] 0.3 Independent review of the planning corrections not yet verified, including B2 and the password confirmation; no open Blocker or Major

## 1. Consent withdrawal, backend (Pull Request 1)

- [x] 1.1 Failing tests first (unit and integration) for every scenario of the `privacy-consent`, `database-roles` and `user-authentication` deltas, including the in-flight turn, two-session consent races, isolation and no log line on a refused commit; record the failing run
- [x] 1.2 Migration `0010` (two nullable columns never inserted at registration) with a downgrade that only drops them; upgrade, downgrade and `alembic check` on a disposable database; verify what the earlier release does against a database at `0010`
- [x] 1.3 Privilege matrix: `UPDATE` of the two new columns; `db-verify` and the role-bound tests pass
- [x] 1.4 Service, endpoint, schema, locked re-read (`FOR NO KEY UPDATE`) in both consent writes, the shared lock in the chat store step and the check before the provider call; commit before responding, log after the commit; classify the new write route in the commit-failure test; tests of 1.1 pass
- [x] 1.5 Update `docs/api-spec.yml` (including `500` and `503` of the withdrawal) and `docs/data-model.md`; regenerate the types and update the profile fixtures; the contract test and `check:api-types` pass

## 2. Account page and withdrawal, frontend (Pull Request 1)

- [x] 2.1 Failing component tests first for the `frontend-account-privacy` scenarios not marked (deletion) and the `frontend-app-shell` delta; record the failing run
- [x] 2.2 Account page that reads the stored profile, links from the shell and the consent screen, consent wording from the stored profile, gate unchanged; tests of 2.1 pass
- [x] 2.3 Spanish copy and the policy draft changes about withdrawal and what a held student may do (the "only the policy and sign-out" sentence and the "withdraw needs help" item); deletion of the account is announced in Pull Request 2; the copy test passes
- [x] 2.4 The owner approves the Spanish copy and the policy draft text of this Pull Request

## 3. Review and Update Existing Unit Tests, Pull Request 1 (MANDATORY)

- [x] 3.1 Review and update existing tests affected (migration head, privileges, consent gate, chat, navigation, policy text)

## 4. Run Unit Tests and Verify Database State, Pull Request 1 (MANDATORY)

- [x] 4.1 Capture the database baseline, run targeted then full unit, integration, privilege and frontend suites, verify the state afterwards and write the report
- [x] 4.2 Mutation checks of the authorization, isolation, consent and lock guards; add them to the report

## 5. Manual Endpoint Testing with curl, Pull Request 1 (MANDATORY - AGENT MUST EXECUTE)

- [x] 5.1 Real server with production arguments on a disposable database with fictitious accounts: success, errors and unauthenticated cases; restore the database state; write the report

## 6. E2E Verification, Pull Request 1 (MANDATORY - AGENT MUST EXECUTE)

- [x] 6.1 Add a Playwright Test specification of the account page and withdrawal with an accessibility scan and run the committed suite
- [x] 6.2 Playwright MCP run on a disposable stack, restore the state, write the report

## 7. Update Technical Documentation and close Pull Request 1 (MANDATORY)

- [x] 7.1 Update `docs/development_guide.md` (consent rollback, withdrawals to apply again after a restore), `docs/technical-debt.md` (TD-003, TD-039, TD-064, TD-072 and new risks) and the roadmap
- [x] 7.2 Independent adversarial review of the code with a privacy focus; no open Blocker or Major
- [x] 7.3 All MUST gates of `docs/base-standards.md` §9 after the last change; `openspec validate --all` passes

## 8. Account deletion (Pull Request 2)

- [x] 8.0 Gate: Pull Request 1 is merged with its own authorisation; branch `feature/personal-data-erasure-deletion` from `main` (a stated deviation from `feature/<change-name>`: the change has two Pull Requests); the owner confirmed `ACCOUNT_DELETE_RATE_LIMIT` at `5/minute` on 2026-12-02
- [x] 8.1 Failing tests first for every `account-erasure` scenario, including the password, its per-account limit, concurrency against a real PostgreSQL (with real chunks, document and subject deletion) and a refused commit; record the failing run
- [x] 8.2 Privilege matrix: `DELETE` on `users` for the API role and removal of the three CLI grants with their inventory exemptions and the tests that list them; extend the table-lock test and TD-052 R4; matrix, inventory and role-bound tests pass
- [x] 8.3 Repository (delete by id, zero rows gives 401, 409 from the foreign key) with the syntax-tree test of E3 and its mutation check, password verification, setting `ACCOUNT_DELETE_RATE_LIMIT` with `.env.example`, service and endpoint; map the concurrent failures of consent, subject creation, enrolment and chat; classify the route in the commit-failure test; tests of 8.1 pass
- [x] 8.4 Add a test that fails when a table gains a reference to `users` without a stated deletion rule
- [x] 8.5 Update `docs/api-spec.yml` (body, `403`, `422`, `429`, `500`, `503`) and `docs/data-model.md`; check the generated types and a real server with the `DELETE` body
- [x] 8.6 Frontend failing tests first (deletion, wrong password, 429, 409, 500, 503, no answer in time, late answer after another sign-in, cleared session and cache), then the confirmation with a password input that is not kept after sending, and the "account deleted" notice
- [x] 8.7 Spanish copy and policy draft about account deletion, approved by the owner
- [x] 8.8 Repeat sections 3 to 6 for account deletion, with their reports
- [x] 8.9 Independent adversarial review with a privacy focus; no open Blocker or Major
- [x] 8.10 Update `docs/development_guide.md` (backups, restore, grants), `docs/technical-debt.md` (TD-029, TD-052, TD-058, TD-064, the separate-role decision before real data and new risks) and the roadmap
- [x] 8.11 All MUST gates of `docs/base-standards.md` §9 after the last change; `openspec validate --all` passes (local gates; `mypy --strict` and the full CI of `main` green on `e6ea2de`, `reports/2026-12-02-closure-ci-and-e7-reconciliation.md`)

## Workflow follow-up

- Applying `0010` and the grants to any persistent database needs its own authorisation and a verified backup.
- Reconcile the items of E7 when `privacy-consent-ui` is archived: the table of what changes and the proposed wording are in `reports/2026-12-02-closure-ci-and-e7-reconciliation.md`; the other change is not edited here and applies it at its own update or archive.
- Spec sync prepared and simulated without conflicts, document corrections done, TD-086 recorded: `reports/2026-12-02-spec-sync-preparation.md`. `/opsx:sync` and the archive need their own authorisation.
- Feature 5 starts only after this change and its own approvals.
