# Tasks

> Prepared and implemented on 2026-12-09, merged in #68 (964365c) and archived in a documentation-only pull request. Follows `docs/openspec-tasks-mandatory-steps.md`. Worktree `../AsistenteIA-fds-wt` from `origin/main` (`b8d573c`), so the paused `ci-reduce-actions-minutes`, the ledger and the untracked local files stay out of the diff.

## 0. Branch

- [x] 0.1 Step 0: branch `feature/fix-open-fds-race` from `origin/main` in a clean worktree

## 1. Tests first

- [x] 1.1 Add `backend/tests/unit/test_server_support.py` (scenarios of the spec, real child process)
- [x] 1.2 Run it against the unchanged helper and record the failing run: only the race scenario fails (`reports/2026-12-09-verification.md`)

## 2. Implementation

- [x] 2.1 `open_fds_in`: skip a descriptor whose link raises `FileNotFoundError`; nothing else changes

## 3. Verification

- [x] 3.1 Step N: existing tests reviewed; the only caller is `test_real_server.py` (`settled`), unchanged
- [x] 3.2 Step N+1: targeted tests 30 times in a row, `ruff check --no-cache`, `ruff format --check`, `mypy --strict app tests`, `openspec validate --all --strict`, full unit suite in the throwaway container; database state not applicable; report in `reports/`
- [x] 3.3 Step N+2: not applicable (no endpoint)
- [x] 3.4 Step N+3: not applicable (no user-facing flow); the end-to-end real-server suite needs PostgreSQL and runs in the CI of the pull request
- [x] 3.5 Step N+4: no `docs/` change needed (test helper only; no contract, standard or command changes)
- [x] 3.6 Mutation check: the new test fails with the old helper (task 1.2); no production code to mutate
- [x] 3.7 Independent adversarial review: not required (not authentication, authorization, personal data or security, standards 9.8); recorded here
- [x] 3.8 Pull request #68: `backend`, `frontend` and `privileges` passed on head b09702c, including `test_real_server.py` (13 passed; integration suite 1360 passed). Merged as 964365c
- [x] 3.9 After the merge: the CI of `main` on 964365c passed (`backend`, `frontend`, `privileges`, CodeQL). This is one green run per event, not proof that the intermittency is gone; what proves the fix is the deterministic race test. Keep watching the next runs of `main`; a repeat of the failure reopens the question
