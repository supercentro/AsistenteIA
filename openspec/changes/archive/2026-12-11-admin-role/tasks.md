# Tasks

> PR 1 of 2. Implementation authorised on 2026-12-10 (B1 to B8 approved); disposable databases and fictitious data only. Published afterwards through Pull Request #77 (`590ef9f`), each step authorised by the owner; no deployment.

## 0. Branch and decisions

- [x] 0.1 Step 0: `feature/admin-role` from `main`
- [x] 0.2 Record B8; `openspec validate admin-role --strict`

## 1. Database and command (tests first)

- [x] 1.1 Failing tests: `0013` up and down, downgrade refused with an admin account, default and column privileges kept; `create-admin` under the CLI role; the application role cannot write the role
- [x] 1.2 Migration, enum, `create-admin`; `alembic check` and `db-verify` clean; head `0013` in existing assertions (L70)

## 2. Access restrictions (tests first)

- [x] 2.1 Failing tests: classification of every route with an admin token; subject list and detail refused; enrollment of an admin; forged claim; registration with `admin`
- [x] 2.2 Guard for teacher or student, explicit branches in the services, `require_admin` (used by PR 2)
- [x] 2.3 `docs/api-spec.yml` and generated types

## 3. Interface (tests first)

- [x] 3.1 Failing tests: home and navigation of an admin, course routes denied, no course request; students and teachers unchanged
- [x] 3.2 Role-aware home, navigation, Spanish strings

## 4. Verification

- [x] 4.1 Step N: update affected unit and component tests and list the assertions changed on purpose
- [x] 4.2 Step N+1: unit and integration suites, database state, report
- [x] 4.3 Step N+2: curl against a real server in a disposable environment, per role
- [x] 4.4 Step N+3: Playwright MCP run and a Playwright Test of the admin sign-in
- [x] 4.5 Step N+4: `data-model.md`, `development_guide.md`, `technical-debt.md`, and the references to the role model in `readme.md`, `openspec/config.yaml`, `backend-standards.md`
- [x] 4.6 Mutation checks: remove the guard; send an admin to the student branch; grant the application the role column
- [x] 4.7 Independent adversarial review (authorization); no open Blocker or Major
- [x] 4.8 MUST gates of `base-standards.md` §9, job `privileges`, `openspec validate --all --strict`, after the last change — evidence: step N+1 report; lessons L71 and L72 (§9.8)

## Workflow follow-up

- Done at sync (2026-12-11), outside the deltas: the Purpose of the `role-based-access` main spec now names the administrator; the account requirement of `frontend-account-privacy` was retitled "An account page for students and teachers", with its Purpose, one sentence and one scenario about the administrator.
