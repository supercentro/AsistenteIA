# Tasks

> **Status: DISCARDED (2026-12-09), by decision of the owner. NOT IMPLEMENTED: the 13 tasks below stay unchecked on purpose** because none was carried out (no branch, test, workflow or documentation change reached `main`). Archived without syncing the delta spec. See `reports/discard-decision.md`.

> Proposal prepared after Explore (2026-11-22); **not approved and not implemented**. It needs the owner's decisions D-C1 to D-C4 (`design.md`). Changing the workflow is a change of infrastructure: no commit, push, pull request or merge without a new authorisation. Follows `docs/openspec-tasks-mandatory-steps.md`.

## 0. Branch

- [ ] 0.1 Step 0: create the branch `feature/ci-reduce-actions-minutes` from `main` before any change. Merge only through a Pull Request.

## 1. Tests first

- [ ] 1.1 A test or script that parses `.github/workflows/ci.yml` and fails if `push` is not limited to `main`, if `pull_request` is missing, if the three jobs `backend`, `frontend` and `privileges` change their step names or lose `continue-on-error` or permissions, or if the concurrency group of a push to `main` is not unique per commit
- [ ] 1.2 Run it before the change and record the failing run in `reports/`

## 2. Implementation

- [ ] 2.1 `.github/workflows/ci.yml`: `on.push.branches: [main]`, `on.pull_request`, and a `concurrency` block (group per pull request, unique per commit for `main`; `cancel-in-progress` only for pull requests). Nothing else changes
- [ ] 2.2 `docs/development_guide.md`: the sentence about when the CI runs, and the rule "open a (draft) pull request to get the CI"
- [ ] 2.3 Mutation checks: restore the `push` trigger for all branches (the test fails), group `main` by `github.ref` (the test fails)

## 3. Verification

- [ ] 3.1 Step N: review and update the existing tests that read the workflow or the documentation
- [ ] 3.2 Step N+1: `openspec validate --all --strict`; the local checks of the project; database state not applicable
- [ ] 3.3 Step N+2: not applicable (no endpoint)
- [ ] 3.4 Step N+3: not applicable (no user-facing flow)
- [ ] 3.5 Step N+4: documentation: `docs/development_guide.md`, `docs/technical-debt.md` if a residual risk remains (branches without a pull request have no CI)
- [ ] 3.6 Independent review (`adversarial-review` skill): concurrency semantics, the unique group of `main`, fork pull requests, the merge-ref behaviour
- [ ] 3.7 Remote validation plan of `design.md`: one run per commit on the pull request, the run after the merge on `main`, two quick pushes cancelling the first run; compare the steps with a run of before

> Open decisions: D-C1 (alternative A), D-C2 (alternative B), D-C3 (branches without a pull request), D-C4 (no caches).
