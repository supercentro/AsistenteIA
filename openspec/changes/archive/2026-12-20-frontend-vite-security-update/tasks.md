## 1. Change branch

- [x] 1.0 Step 0: create the branch `feature/frontend-vite-security-update` from `main` (done in worktree `AsistenteIA-vite-wt`).

## 2. Test first

- [x] 2.1 Add the lock-file advisory test to `backend/tests/unit/test_repository_security.py` and record its failing run on `vite` 8.3.5 (command and failure summary). *(failing run recorded in `reports/2026-12-20-verification.md`)*

## 3. Update

- [x] 3.1 Raise `vite` to 8.3.7 (`package.json` floor and lock) with the smallest lock diff; list every package whose entry changed and justify any besides `vite`. *(vite and what it requires only; listed in the report)*
- [x] 3.2 Run `npm ci` from the lock to prove it is consistent, and the new test passes.
- [x] 3.3 Mutation check: restore 8.3.5 in a temporary copy of the lock and show the test fails.

## 4. Verification (agent executes; the owner's ports 5173 and 8000 are not used)

- [x] 4.1 Review and update existing unit tests (none expected to change); run frontend lint (ESLint, Prettier), `tsc` strict, the full Vitest suite with the report, and the production build. *(clean; 1193 passed)*
- [x] 4.2 Run the backend unit suite for the repository-security file and the ruff/mypy gates on the changed Python file. *(mypy blocked on this host, covered by CI)*
- [x] 4.3 Manual check: start the patched dev server on a free port in a throwaway process (id recorded, stopped by id), request `/` and confirm 200 and the loaded Vite version; confirm the crafted `__vite-browser-external` request from the advisory does not return a file outside the allow list (against a decoy file created in the scratchpad). Report outputs without secrets.
- [x] 4.4 E2E: run the committed Playwright suite only against a disposable stack on other ports, or record why it is not applicable to a dev-dependency patch bump (no application code changed). *(not applicable: no application code changed; reason in the report)*
- [x] 4.5 Documentation: no `docs/` change is needed (record this check); `docs/technical-debt.md` is not edited here; if the owner wants the closed alert noted there, it is a separate decision.
- [x] 4.6 Final verification of the MUST gates of `docs/base-standards.md` section 9 after the last edit; `openspec validate frontend-vite-security-update --strict`.
- [x] 4.7 Publish the pull request with the evidence; no merge and no archive without the owner's authorisation; the owner decides when to rebuild the frontend container (not done here). *(PR #147 opened; no merge, no archive, no rebuild)* *(2026-12-20: merged by the owner's authorisation as PR #147 and archived afterwards)*
