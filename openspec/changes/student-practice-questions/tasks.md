# Tasks

Order of `docs/openspec-tasks-mandatory-steps.md`. Each group: failing tests first, with the failing run recorded.

## 0. Branch

- [x] 0.1 Work on `feature/student-practice-questions` from `main`

## 1. Backend

- [x] 1.1 Failing tests: switches (each off, both on), roles, enrolled, not enrolled, unenrolled, foreign and malformed identifiers, drafts invisible, only drafts, unpublished, deleted document, exact response fields, consent missing, outdated and withdrawn
- [x] 1.2 Setting `STUDENT_PRACTICE_ENABLED`, traced to every test and list that enumerates settings and routes (lessons L73)
- [x] 1.3 Repository reads scoped by enrolment and `published`; service; student schemas and the two routes
- [x] 1.4 Scenarios of the new routes in the role-bound and least-privilege suites; confirm that no new database grant is needed

## 2. Frontend

- [x] 2.1 Failing component tests: list, empty state, answering without a request, feedback, summary figures, suggestion rules at their limits, starting again, keyboard, focus, plain text, switch off, teacher refused
- [x] 2.2 Practice page, route behind the student role and the switch, link from the subject list, strings in Spanish
- [x] 2.3 Mocked Playwright test: practise at 320 px with no accessibility violation and no request on answering

## 3. Contracts and documentation

- [x] 3.1 `docs/api-spec.yml` and generated types; switches in the `.env.example` files and `docs/development_guide.md`; `docs/technical-debt.md` (TD-104: students can now be shown published questions when switched on)

## 4. Verification

- [x] 4.1 Unit and integration tests, database verification and report (AGENT MUST EXECUTE)
- [x] 4.2 Manual calls with curl against a disposable stack with the fake model, with the negative cases (AGENT MUST EXECUTE)
- [x] 4.3 Playwright MCP on the real backend and the committed Playwright suite (AGENT MUST EXECUTE)
- [x] 4.4 All MUST gates of `docs/base-standards.md` section 9 after the last change
- [x] 4.5 Independent adversarial review and corrections

## Workflow follow-up

- Commit, push, Pull Request, merge and archive each need the owner's authorisation.
- Enabling either switch, real students and any stored answer need their own decision.
