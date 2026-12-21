# Tasks

Every group writes its failing tests first and records the failing run in `reports/` (base-standards section 9.2). Frontend work follows `ai-specs/agents/frontend-developer.md`.

## 0. Setup: feature branch (MANDATORY - FIRST STEP)

- [x] 0.1 Work on `feature/redesign-interface-themes-and-navigation`, created from `main`, in the worktree `AsistenteIA-kan2-wt`; verify with `git branch --show-current`
- [x] 0.2 Capture "before" screenshots of every screen on an isolated frontend (not 5173) with synthetic or mocked data; verify the files are in `reports/evidence/before/`

## 1. Foundation

- [x] 1.1 Failing tests: tokens in both themes (contrast table), no palette class in any component or page, selector with system, light and dark; system default and live system change; remember light and dark; back to system removes the value; invalid or unavailable storage; nothing else stored
- [x] 1.2 Tokens with `light-dark()`, turquoise accent, theme module and three-option selector on signed-in and signed-out screens; verify the tests of 1.1 for theme and contrast pass
- [x] 1.3 Failing tests of the shell: destinations per role and switch, inside and outside a subject, collapse, narrow menu with Escape and focus return, subject name from cache, generic label when absent, dropped when not available or not allowed, none from a previous subject or user, no request
- [x] 1.4 Side navigation, icons and base components; verify the tests of 1.3 and the automated accessibility scan pass
- [x] 1.5 Update `docs/frontend-standards.md` section 4.1 only (palette, two themes, theme storage, coverage of the token test); verify it matches the code

## 2. Student

- [x] 2.1 Failing tests of the source panel: latest answer, choosing one, no duplicate, cited and retrieved apart, change and deletion of conversation, text not interpreted
- [x] 2.2 Chat layout and source panel; verify 2.1 and the existing chat tests pass
- [x] 2.3 Restyle subjects, preferences, practice, saved history, evolution, overview and suggestions; verify their tests pass and the palette check is green for these files

## 3. Teacher

- [x] 3.1 Failing tests of the materials screen: owner, other teacher or unknown subject, student, anonymous, loading, empty, failure, drop of one and of several files, back links
- [x] 3.2 Materials route and screen, drop area; subject page without the document list; verify 3.1 and the existing material and enrolment tests pass
- [x] 3.3 Restyle subject, practice questions, document topics, activity, ranking, signals and suggestions without changing their figures or wording; verify their tests pass and the palette check is green

## 4. Authentication, account and administration

- [x] 4.1 Restyle login, registration, MFA step, consent, privacy, account, admin home, usage, forbidden and not-found; verify their tests pass and the palette check covers every component and page

## 5. Review and Update Existing Unit Tests (MANDATORY)

- [x] 5.1 Review the tests touched by the shell, route and token changes; verify no behaviour assertion was removed or weakened and list the changed ones in the report

## 6. Run Unit Tests and Verify Database State (MANDATORY)

- [x] 6.1 Run `typecheck`, `lint`, `format:check`, `test:coverage`, `check:api-types` and `build`; verify all pass and coverage stays at or above the thresholds
- [x] 6.2 Verify that the diff touches no file under `backend/`, `docker/` or `docs/api-spec.yml`, and record row counts of the disposable database before and after task 8 (unit tests use no database); write `reports/YYYY-MM-DD-step-N+1-unit-test-and-db-verification.md`

## 7. Manual Endpoint Testing with curl (MANDATORY - AGENT MUST EXECUTE)

- [x] 7.1 The change adds no endpoint: on a disposable stack run with curl the existing document requests the new screen uses (list as owner, as another teacher 404, as student 403, anonymous 401), restore the state and record it in `reports/`

## 8. E2E Verification (MANDATORY - AGENT MUST EXECUTE)

- [x] 8.1 Extend `e2e/ui-redesign.mocked.spec.ts` to every screen at 320, 360, 768 and 1280 px in both themes, with targets and keyboard navigation, the three selector options under an emulated dark and light system, and a long subject name in the navigation; verify it passes
- [x] 8.2 Run the whole `npm run test:e2e` against a dev server on another port (`E2E_BASE_URL`), never 5173 or 8000; verify it passes
- [x] 8.3 With Playwright MCP on a disposable stack with synthetic data and a substitute model, walk each role in both themes, including an upload and its deletion; restore the state; save "after" screenshots and a report in `reports/`

## 9. Update Technical Documentation (MANDATORY)

- [x] 9.1 Independent adversarial review (`adversarial-review` skill, separate subagent): route guard, stored data, cached subject name, accessibility in both themes; no open blocker or major
- [x] 9.2 After tasks 6, 8 and 9.1, update the TD-112 entry of `docs/technical-debt.md` strictly from their evidence: list the screens validated in both themes and at the four widths, close the entry only if every screen it names was validated, and otherwise keep it open naming what remains; verify each claim points to a report and `openspec validate --all --strict` passes
- [x] 9.3 Final check of the MUST gates of `docs/base-standards.md` section 9 after the last change, pull request and CI green

## 10. Second iteration: visual refinement (approved 2026-12-21)

Reference: the KAN-2 mockups and design decisions 8 and 12-17. Failing tests first, red runs recorded in `reports/`. No file under `backend/`, `docker/` or `docs/api-spec.yml`.

- [x] 10.1 Failing tests, then the shared base: fluid width, page header with breadcrumb, surfaces and type tokens, indicator cards with icons, table and form styles, refined navigation; verify contrast, breadcrumb and name tests pass
- [x] 10.2 Failing tests, then chat (author icon, server time, compact conversation list and composer, cited snippets open in the panel) and materials (table, Spanish file control, drop area); verify 2.1 and material tests still pass
- [x] 10.3 Failing tests, then column charts with their tables, activity and usage layouts; verify same values in chart and table and the withheld-value cases
- [x] 10.4 Recompose the remaining screens (subject list and page, topics, signals, suggestions, practice, history, evolution, overview, account, signed-out, errors); verify their tests pass
- [x] 10.5 Review touched tests (none weakened); run typecheck, lint, format:check, test:coverage, check:api-types, build and `openspec validate --all --strict`
- [x] 10.6 Extend the browser checks to 1920 and 2560 px in both themes and run `npm run test:e2e` on another port; repeat the task 7.1 curl checks only if a request changed, and say so
- [x] 10.7 Compare every screen with the mockups on the 15273 demo, both themes and each role; save screenshots and a report, with what differs and why
- [x] 10.8 Update `docs/frontend-standards.md` section 4.1 and the TD-112 entry from the evidence; independent adversarial review with no open blocker or major
- [x] 10.9 Owner's visual approval on the demo, then commit, push to PR #155 and CI green (approved 2026-12-21; PR #155, 9 of 9 checks green on 7163b2c; no merge or archive)

## Workflow follow-up

- Merge only with the owner's approval; update the local stacks only with a separate authorisation.
- Archive after the merge; KAN-2 and KAN-4 are updated in Jira on the owner's instruction.
