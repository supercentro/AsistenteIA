# Tasks

Every code task follows TDD: run the new test first, see it fail and record the command and failure in `reports/` (`docs/base-standards.md` §9.2). Agents: `ai-specs/agents/backend-developer.md` and `frontend-developer.md`.

## 0. Setup (MANDATORY - FIRST STEP)

- [x] 0.1 Create branch `feature/ai-quality-dashboard` from `main` in the worktree `../AsistenteIA-quality-wt` (the main folder holds unrelated staged files, which are not touched); move this change folder there; verify with `git status` that only the change is present
- [x] 0.2 Verify `openspec validate ai-quality-dashboard --strict` passes

## 1. Data and manifest

- [x] 1.1 Write failing tests: each file of `backend/app/quality_data/` equals its archived source, and every `presentation` value of `index.json` equals the one derived from the archived trial report and traces (design, decision 2)
- [x] 1.2 Add the two result files and `index.json`; verify the tests pass and the built `api` image contains the folder

## 2. Backend

- [x] 2.1 Failing unit tests of the repository: valid files; missing, malformed, wrong schema, path-like file name, duplicate `run_id`; logs hold no content
- [x] 2.2 Implement `schemas/rag_quality.py` and `repositories/rag_quality_repository.py`; verify 2.1 passes
- [x] 2.3 Failing unit tests of the service: counts, abstentions, withheld DeepEval scores, baselines that disagree, comparison (synthetic fixtures under `tests/`), parity with `comparison.py`
- [x] 2.4 Implement `services/rag_quality_service.py`; verify 2.3 passes and that no model client or evaluation module is imported (test)
- [x] 2.5 Failing integration tests: 401, 403 (student, teacher, setting on and off), 404 (off, unknown run), 422 (bad identifier, same run), 200 with the stored figures, admin without second factor, route classification test
  - Deviation: the first failing run of the API integration tests was not recorded on its own (`reports/2026-12-24-tdd-evidence.md`).
- [x] 2.6 Add the setting, dependency, router and `.env.example` entry; verify 2.5 passes
- [x] 2.7 Update `docs/api-spec.yml` and verify the contract check of the repository passes

- [x] 2.8 Comparability (TD-120): failing tests, then `series` on every run, `scored`, `total` and `same_cases` on every compared metric, and `api-spec.yml`
- [x] 2.9 Guards (TD-120 (1) and (2)): the service and the harness name the same producer fields; every run of the manifest has a derivation from archived evidence

## 3. Frontend

- [x] 3.1 Generate the API types; add `ragQualityService.ts` and `useRagQuality.ts` with failing tests first; verify they pass
  - Deviation: no separate service and hook tests; the page tests cover both through MSW (same report).
- [x] 3.2 Failing tests, then the switch, route, navigation item, «Administración» heading, admin home link and Spanish strings; verify navigation and route tests for the three roles and both switch values
- [x] 3.3 Failing tests, then the page with accessible tabs and «Resumen» as in `mockups/` (notice, four cards, two engine panels, comparison card, consumption table); verify loading, empty, error, forbidden and unreadable states
- [x] 3.4 Failing tests, then «Ejecuciones» with history charts and equivalent tables; verify the single-point case
- [x] 3.5 Failing tests, then «Comparativas»: no comparable runs, incompatible and compatible (fixtures)
- [x] 3.6 Failing tests, then «Detalle por caso» with filters and announced count; verify withheld and unscored values
- [x] 3.7 Verify the design token and contrast tests, the accessibility helper and the copy test pass

- [x] 3.8 Comparability (TD-120): failing tests, then histories by series, coverage columns and warning, default pair inside a series, and run identifiers where a date is ambiguous

## 4. Review and Update Existing Unit Tests (MANDATORY)

- [x] 4.1 Update tests of the admin navigation, admin home, shell and route roles that assume one administrator screen; verify both suites pass

## 5. Run Unit Tests and Verify Database State (MANDATORY)

- [x] 5.1 Record the database baseline, run targeted and full backend and frontend suites against a disposable `_test` database, verify the database is unchanged and write `reports/YYYY-MM-DD-step-N+1-unit-test-and-db-verification.md`
  - Deviation: no database baseline was taken before the suites; they ran on databases created for this change, and the manual stack was read only afterwards (step N+1 report).

- [x] 5.2 Testing deviations: direct tests of `ragQualityService.ts` and `useRagQuality.ts`, mutation checks of the API guards, and every suite again with a database baseline taken first and compared after

## 6. Manual Endpoint Testing with curl (MANDATORY - AGENT MUST EXECUTE)

- [x] 6.1 On an isolated stack with the real server command, call the three operations as anonymous, student, teacher and administrator (setting on and off, bad identifiers), restore the data and write the report

## 7. E2E Verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 7.1 Add the mocked spec `admin-quality.mocked.spec.ts` (four tabs, both themes, narrow window) and run `npm run test:e2e` on ports that do not reach the owner's stack
- [x] 7.2 Verify the real backend flow with Playwright MCP, compare light and dark screenshots with `mockups/`, confirm no model call is recorded, and write the report

## 8. Update Technical Documentation (MANDATORY)

- [x] 8.1 Update base-standards §8 (D3), `openspec/config.yaml` scope context, `development_guide.md` (switches and how to add a run), `frontend-standards.md` if a shared piece is added, and `technical-debt.md` (duplicated comparison rules, figures limits, one run per engine); verify with the `update-docs` skill

## 9. Final Verification

- [x] 9.1 Re-run every MUST gate of base-standards §9 after the last change (tests, `mypy --strict`, `ruff`, ESLint, Prettier, `alembic check`, `openspec validate --strict`) and record the results
- [x] 9.2 Independent `adversarial-review` by a clean-context session (authorization); no open blocker or major

- [x] 9.3 After the TD-120 changes: gates again, the real-backend browser flow on an isolated stack, and a second independent review of the delta
- [x] 9.4 Isolated local demo with the stored results for the owner's visual approval

## Workflow follow-up

- Pull Request to `main`; archive after review; record AI usage in `prompts.md` only with the owner's approval; remove the worktree per base-standards §7.1.
