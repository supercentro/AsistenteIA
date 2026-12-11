# Tasks

> PR 2 of 2. Planned on 2026-12-10; implementation authorised on 2026-12-11 on `feature/llm-usage-dashboard` from `d525c4f`. No commit, push, PR or archive is authorised.

## 0. Branch

- [x] 0.1 Step 0: `feature/llm-usage-dashboard` from `main`; `openspec validate llm-usage-dashboard --strict`

## 1. Data access (tests first)

- [x] 1.1 Failing tests: the application role reads the listed columns only, not `id`, cannot update or delete; what it can read of system columns; matrix and inventory
- [x] 1.2 Column select, grant

## 2. Endpoint (tests first)

- [x] 2.1 Failing tests: 401, 403 per role with the setting on and off, 404 when off, filters and extremes, unknown figures, equality with the command, budget states, no identifiers in response or logs, route classification
- [x] 2.2 `docs/api-spec.yml`; settings (validated when on); structured budget in the shared function with the command unchanged; service and endpoint
- [x] 2.3 Budget states with unknown consumption (failing tests first): a call without attempt count, price, or a token count that has a price is `cannot be checked`, never `within`; known consumption over the limit stays `passed`; the command unchanged

## 3. Screen (tests first)

- [x] 3.1 Failing tests: route per role, navigation link only for `admin` with the setting on, interface setting, filters, loading, error and empty states, unknown never zero, table equivalent
- [x] 3.2 Load the `dataviz` skill; page, hook, service, generated types, Spanish strings, SVG or CSS charts

## 4. Verification

- [x] 4.1 Step N: update affected tests and list the assertions changed on purpose
- [x] 4.2 Step N+1: unit and integration suites, database state, report
- [x] 4.3 Step N+2: curl against a real server in a disposable environment with fictitious rows, per role
- [x] 4.4 Step N+3: Playwright MCP run and a Playwright Test of the dashboard, including the denied roles
- [x] 4.5 Step N+4: `data-model.md`, `development_guide.md`, `technical-debt.md`
- [x] 4.6 Mutation checks: remove the guard; return a record or identifier; show unknown as zero; grant update
- [x] 4.7 Independent adversarial review (authorization, data exposure); no open Blocker or Major
- [x] 4.8 MUST gates of `base-standards.md` §9, job `privileges`, `openspec validate --all --strict`, after the last change

## Notes

Sections 1 and 2 were written on 2026-12-11 before they could run; they ran later that day in disposable containers (reports). The backend failing run was recorded afterwards against `d525c4f` (deviation noted in the Step N+1 report).
