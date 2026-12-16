# Tasks

Work in `frontend/` following `ai-specs/agents/frontend-developer.md` and `docs/frontend-standards.md`. Tests are written and seen failing before the code; record the failing output in `reports/`.

## 0. Setup: Create Feature Branch (MANDATORY - FIRST STEP)

- [x] 0.1 Get approval of the accent colour (design.md) and record it there
- [x] 0.2 Fetch, then create `feature/ui-minimalist-redesign` from up-to-date `main` in a worktree `AsistenteIA-ui-redesign-wt`, move these planning artifacts into it, and verify with `git status -sb` and `git log -1`
- [x] 0.3 Run `typecheck`, `lint`, `format:check`, `test:coverage`, `test:e2e` (on a free port through `E2E_BASE_URL`, never the owner's 5173/8000) and `build`; record the results and the bundle sizes as the baseline in `reports/`
- [x] 0.4 Capture "before" screenshots of login, registration, consent, privacy, subjects (student and teacher), chat, one teacher page, account and one practice page at 360, 768 and 1280 px into `reports/screenshots/before/`, with fictitious data

## 1. Base: tokens and components

- [x] 1.1 Write a failing test that computes the contrast of the token pairs in `index.css`, then add the `@theme` tokens until it passes
- [x] 1.2 Write a failing source test that rejects palette classes in the listed redesigned files; extend its list as each group below is done, and end with it passing for all of them
- [x] 1.3 Write failing tests for `Button` `danger` and `ghost` and for the destructive confirm of `ConfirmPanel`, then implement; verify `shared.test.tsx` and `ConfirmPanel.test.tsx` pass
- [x] 1.4 Restyle `FormField`, `TextAreaField`, `Alert`, `EmptyState`, `ErrorState` and `LoadingState` with tokens and unchanged props; verify their existing tests pass
- [x] 1.5 Write failing tests for `Card`, `PageHeader` (single `h1`, back link) and `AuthLayout`, then implement them and the shared text-link style

## 2. Structure: signed-in frame

- [x] 2.1 Write failing tests for the current navigation item and unchanged destinations per role, then restyle `AppShell` (header, 44 px navigation targets, content width); verify `App.test.tsx` passes

## 3. Student screens

- [x] 3.1 Restyle `LoginPage` (including the code step) and `RegisterPage` with `AuthLayout`; verify their tests and the automated accessibility scan pass
- [x] 3.2 Restyle `ConsentPage`, the `PrivacyPage` container and `PolicyView` with a 44 px consent control; verify `consentGate`, `ConsentPage` and `PrivacyPage` tests pass with no text or policy version change
- [x] 3.3 Write a failing test for "at most one primary action" on the subject list, then restyle `SubjectsPage`, `HistorySection` and, for the teacher view, `CreateSubjectForm`; verify `SubjectsPage` and `CreateSubject` tests pass
- [x] 3.4 Write failing tests for the collapsed preferences panel and the secondary "save", then wrap `PreferencesPanel` in the disclosure; verify `ChatPreferences.test.tsx`
- [x] 3.5 Write failing tests for the conversation toggle (expanded state, collapse on choose and new, focus, disabled while pending), then implement it in `ConversationList`, with its label in `strings.es.ts`
- [x] 3.6 Restyle `ChatPage`, `ChatThread`, `MessageBubble`, `SourcesBlock`, `QuestionBox` and `ChatUnavailable` (compact notice, discreet sources, 44 px summaries); verify every `Chat*` test passes unchanged in its assertions on sources, errors, focus and plain text

## 4. Verification

- [x] 4.1 Review and update existing unit tests (MANDATORY): no assertion removed to make a test pass; `copy.test.ts` passes
- [x] 4.2 Run unit tests and verify database state (MANDATORY): run `test:coverage` (thresholds hold), confirm the database is untouched because tests use MSW, and write `reports/YYYY-MM-DD-step-4.2-unit-test-and-db-verification.md`
- [x] 4.3 Manual endpoint testing with curl (MANDATORY, AGENT MUST EXECUTE): no endpoint changes, so confirm the diff touches no `backend/`, `docs/api-spec.yml` or `frontend/src/services/`, and check login and subject list with curl against the isolated stack used in 4.5; record it in `reports/`
- [x] 4.4 Add `e2e/ui-redesign.mocked.spec.ts` (no horizontal scroll or clipping and 44 px targets at 320, 360, 768 and 1280 px; conversation toggle on narrow screens; one primary button per view), update the specs affected by the disclosures, and run `npm run test:e2e`
- [x] 4.5 Verify in a real browser with Playwright MCP against an isolated stack with fictitious data (MANDATORY, AGENT MUST EXECUTE): full student flow, keyboard only, contrast and focus review, teacher, account and practice pages still working; save "after" screenshots and the report, and leave the database as found
- [x] 4.6 Merge `main` into the branch (PR #126 may have landed), then run `typecheck`, `lint`, `format:check`, `test:coverage`, `check:api-types`, `test:e2e` and `build`; compare bundle sizes with 0.3 and confirm no new dependency in `package.json`

## 5. Documentation and review

- [x] 5.1 Update `docs/frontend-standards.md` with the tokens, base components and the primary-action rule (MANDATORY)
- [x] 5.2 Add the mixed look of teacher and practice screens, and the practice screens without a redesign story, to `docs/technical-debt.md`
- [x] 5.3 Get an independent adversarial review (consent and login screens change) with no open blocker or major finding; save it in `reports/`
- [x] 5.3a Fix the review findings with failing tests first: list states and deletion messages visible on narrow screens, preferences panel opening on a message, teacher subject name size, focus in forced colours, narrow-width coverage, accurate 4.5 report
- [x] 5.4 Check the MUST gates of `docs/base-standards.md` section 9 after the last change and record the result

## Workflow follow-up

- Open the pull request to `main` when the owner asks, and remove the worktree after it is merged (`docs/base-standards.md` section 7.1).
- Ask before recording AI usage in `prompts.md`.
- Archive the change with `/opsx:archive`.

## 6. Findings of the second independent review (PR #127)

- [x] 6.1 Failing tests first: enrolment removal and consent withdrawal confirmations are not destructive; a browser test that deletes a conversation on a narrow screen finds the focus on the list heading (checked by removing `flushSync`)
- [x] 6.2 Add `destructive` to `ConfirmPanel` and pass `false` in the two confirmations that delete nothing
- [x] 6.3 Correct the wording of TD-112 (teacher subject list is restyled)
- [x] 6.4 Run all frontend gates and `openspec validate --strict` after the last change, record the review and the results in reports
- [x] 6.5 Commit, push to PR #127 and update its description; no merge and no archive
