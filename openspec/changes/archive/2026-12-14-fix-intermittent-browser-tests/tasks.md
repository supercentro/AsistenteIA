# Tasks

The backend, database and `curl` steps of `docs/openspec-tasks-mandatory-steps.md` do not apply: only the frontend changes.

## 1. Cause

- [x] 1.1 Reproduce both failures in a disposable container and identify their causes
- [x] 1.2 Write the component test that fails before the fix

## 2. Fix

- [x] 2.1 Rebuild the topic editor when the stored revision changes
- [x] 2.2 Accept the previous 30 s step in the sign-in stub

## 3. Verification

- [x] 3.1 Vitest, typecheck, lint, format, build, Playwright mocked suite, forced step change and repetitions
- [x] 3.2 Manual check of the page in a real browser
- [x] 3.4 Independent adversarial review and corrections
- [x] 3.3 CI green on the Pull Request; then update TD-089 and TD-105 (PR #109; CI of `main` at `480445c` green)

## Workflow follow-up

- Commit, push, Pull Request, merge and archive each need the owner's authorisation.
