# Tasks

Tests come first; each group records its failing run in `reports/` before the code
(`docs/base-standards.md` §9.2). Frontend only. Disposable environments with fictitious data; no
persistent database is written and no stack is started against a persistent volume. No model is
called. Nothing starts until group 0 is complete. Work in the worktree `AsistenteIA-f7`.

## 0. Setup: Create Feature Branch (MANDATORY - FIRST STEP)

- [x] 0.1 Confirm branch `feature/teacher-pedagogical-recommendations` from an up to date `origin/main` in the isolated worktree; verify with `git status` that no foreign file is included
- [x] 0.2 Record in `reports/` the owner's authorisation to implement, the approval of `VITE_TEACHER_RECOMMENDATIONS_ENABLED` (design D6), of practice inside each suggestion (D3) and of the draft copy as a starting point (D8); stop if any is missing

## 1. Rules

- [x] 1.1 Write failing unit tests for the composition: one suggestion per source row, each section a function of its own response (same output with and without the topic in the other), order by file, page, title and id (not by figure), practice carrying its basis, window and topic-count mismatch giving nothing, empty and hostile titles
- [x] 1.2 Implement the pure rules module with no threshold of its own; tests, `tsc`, lint and format pass; a mutation of the order, of the window check and of the independence of the sections makes a test fail

## 2. Switch

- [x] 2.1 Write failing tests for the switch: only `true`, and only with the signals switch effective
- [x] 2.2 Add the switch to `lib/features.ts`, `vite-env.d.ts`, `.env.example` (`false`) and the Playwright configuration; tests pass; the approval is recorded in the step 0 report and listed in `docs/frontend-standards.md` §5 (edit authorised by the owner after the review, 2026-11-30)

## 3. View

- [x] 3.1 Write failing component tests with MSW for every scenario of the spec: roles, not owner, either source 404, one failing read and retry of both, window mismatch, one request each and none that writes, nothing stored, two sections, absence, how the reinforce section was counted and its link, the weeks covered, no score or priority, wording scan, only navigation and retry as controls, statements and left-out documents, loading and empty states, hostile title, subject change, keyboard and `vitest-axe`
- [x] 3.2 Add the strings, page, route and link on the subject page, with a hook of its own over the two existing services (design D1b); tests, coverage thresholds, `tsc`, lint, format and the copy test pass; dashboard, ranking and signals files unchanged

## 4. Review and Update Existing Unit Tests (MANDATORY)

- [x] 4.1 Review the tests this change touches (subject page link, routes, features, copy) and the CI jobs that read frontend files; record the review

## 5. Run Unit Tests and Verify Database State (MANDATORY - AGENT MUST EXECUTE)

- [x] 5.1 Run the frontend suite with coverage and `check:api-types`; confirm `git diff` has no backend, contract or data-model file; record the state of the disposable database used by group 7 before and after; write `reports/YYYY-MM-DD-step-5-unit-test-and-db-verification.md`

## 6. Manual Endpoint Testing with curl (MANDATORY - AGENT MUST EXECUTE)

- [x] 6.1 No endpoint is added or changed. Against the disposable backend with fictitious data, curl the two source reads as owner, other teacher, student, without token and with each switch off, and record that the answers are the ones the view handles; restore nothing because nothing is written

## 7. E2E Verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 7.1 Add the mocked Playwright spec (view, not available, forbidden, mismatch and retry, 320 px, keyboard) and run `npm run test:e2e`
- [x] 7.2 With Playwright MCP against a disposable stack on free ports with fictitious data and the switches on: owner sees suggestions that match the two source responses; another teacher and a student do not; with the switch off there is no link or page; record it and remove the environment

## 8. Independent review

- [x] 8.1 `adversarial-review` by a separate clean-context session (personal data, `docs/base-standards.md` §9.8): inference and misuse, wording, absence, authorization; fix findings with failing tests first; no open Blocker or Major

## 9. Update Technical Documentation (MANDATORY)

- [x] 9.1 Update `docs/development_guide.md` (switch and how to try it), `docs/technical-debt.md` (the view added to the open inference risks and the lack of pedagogical validation), `docs/roadmap.md` (Feature 7 state, R-D1, and the outdated "not merged" line of Feature 3) and `docs/lessons-learned.md` if any

## 10. Final verification

- [x] 10.1 After the last change: MUST gates of `docs/base-standards.md` §9 for the frontend and the repository checks CI runs, `openspec validate teacher-pedagogical-recommendations --strict`, and the owner's approval of the final Spanish copy recorded; confirm that every switch is `false` in the committed files

## Workflow follow-up

- Commit, push, Pull Request, merge and deployment only with the owner's authorisation.
- Archive only when `docs/base-standards.md` §9.8 allows it; the changes this one depends on are not archived either.
- Before any real use: legal evaluation, pedagogical validation, TD-003, TD-063, TD-064, TD-072 and the open inference risks.
