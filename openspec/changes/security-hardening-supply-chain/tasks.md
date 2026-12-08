# Tasks

> Proposal prepared 2026-12-08; **not approved and not implemented**. It needs the owner's decisions D-S1 to D-S9 (`design.md`). Changing workflows and repository settings is a change of infrastructure: no commit, push, pull request, merge or settings change without a new authorisation. Follows `docs/openspec-tasks-mandatory-steps.md`. Start from `main`, never from `feature/ci-reduce-actions-minutes`.

## 0. Branch

- [x] 0.1 Step 0: create the branch `feature/security-hardening-supply-chain` from `main` before any change, **in a clean worktree from `origin/main`** so the paused `ci-reduce-actions-minutes` work, the ledger and the untracked local files stay out of the diff. Merge only through a Pull Request
- [x] 0.2 Baseline: read-only snapshot (`gh api` GET) of the repository settings, the ruleset `protect-main`, Actions permissions and fork approval, saved in `reports/` with its SHA-256; no secret or personal data in it

## 1. Tests first

- [x] 1.1 Add `backend/tests/unit/test_repository_security.py` that parses the workflows, `dependabot.yml` and `SECURITY.md` and fails if: a non-local `uses:` is not a 40-hex SHA with a version comment; any workflow uses `pull_request_target` or `secrets.`; `dependabot.yml` is missing, lacks `github-actions`, a weekly schedule, grouping or an open-PR limit; `codeql.yml` is missing, lacks the languages, the triggers or the job-level `security-events: write`, or gives write permissions at workflow level; `SECURITY.md` is missing, lacks the sections of the spec, or contains an e-mail address; the jobs `backend`, `frontend` and `privileges` change names or lose `continue-on-error`/permissions
- [x] 1.2 Run it in the throwaway container before any change and record the failing run in `reports/`

## 2. Implementation

> Implemented locally on 2026-12-08, **uncommitted** (no commit was authorised): the five commits below are made at publication; until then each control's file set is listed in `reports/rollback-check.md`. Tasks 3.7, 3.8 and 3.9 need the pull request and the owner's separate authorisations. One commit per control (tests, SHA pinning, `dependabot.yml`, `codeql.yml`, `SECURITY.md` and docs), so each can be reverted alone.

- [x] 2.1 Resolve each action's SHA from its release tag through the GitHub API (read-only), record tag and SHA in `reports/`, and pin `actions/checkout`, `astral-sh/setup-uv` and `actions/setup-node` in `ci.yml` with a version comment. Nothing else in `ci.yml` changes
- [x] 2.2 `.github/dependabot.yml` per D-S2 and D-S3
- [x] 2.3 `.github/workflows/codeql.yml` per D-S4 and D-S5 (pinned actions, triggers `pull_request` and `push: branches: [main]` plus weekly schedule, job-level `security-events: write` only)
- [x] 2.4 `SECURITY.md` per D-S8
- [x] 2.5 Mutation checks: replace a SHA by a tag (the test fails); add `pull_request_target` (fails); give workflow-level `security-events: write` to CodeQL (fails); put an e-mail in `SECURITY.md` (fails). Use copies and the `CI_WORKFLOW_UNDER_TEST` pattern, normalising line endings first
- [x] 2.6 Docs: `docs/development_guide.md` (actions pinned, Dependabot, CodeQL, how to read the alerts, the public-to-private table); `docs/technical-debt.md` entries: platform controls lost when private, CodeQL not required, non-blocking audits, no-bypass ruleset

## 3. Verification

- [x] 3.1 Step N: review and update existing tests that read the workflows (`test_ci_workflow.py`) so they still pass with pinned references
- [x] 3.2 Step N+1: `openspec validate --all --strict`; the local checks of the project (ruff `--no-cache`, format, `mypy --strict`, the unit suite in the throwaway container); database state not applicable
- [x] 3.3 Step N+2: not applicable (no endpoint)
- [x] 3.4 Step N+3: not applicable (no user-facing flow)
- [x] 3.5 Step N+4: documentation of 2.6
- [x] 3.6 Independent review (`adversarial-review` skill, separate subagent): supply-chain, permissions, fork behaviour, Dependabot PR trust, CodeQL triggers, interaction with `ci-reduce-actions-minutes`, wording of `SECURITY.md`
- [x] 3.6b Rollback check before publishing: for each control (SHA pinning, Dependabot, CodeQL, `SECURITY.md`) list its file set, apply the revert on a throwaway branch or copy, and show the tests and the three required jobs still pass without it and without the other controls; record the result in `reports/rollback-check.md`. A control without a verified rollback is not published
- [ ] 3.7 Remote validation on the pull request: `backend`, `frontend` and `privileges` pass with pinned actions and the steps match a run of before; CodeQL runs and uploads (or is skipped for a fork); `gh api` read-only check that `protect-main` still lists exactly the three checks
- [ ] 3.8 Repeat the baseline snapshot after the merge and compare it with 0.2: any difference in the phase 1 and 2 protections is a stop condition (design, "Stop rule"); the minimal reversal is proposed to the owner and not executed on `main` or in GitHub settings without approval
- [ ] 3.9 **`SECURITY.md` names private vulnerability reporting as its channel, so it is not merged before that setting is on (or both are done together).** After the merge, with separate authorisation for each setting: enable Dependabot security updates and private vulnerability reporting; optionally "require actions pinned to a SHA" (D-S9); record the first Dependabot alert or PR and the first CodeQL result

> Open decisions: D-S1 to D-S9. Not in this change: paid features, required CodeQL, version updates of uv/npm/docker, the private-repository scanner (D-S6), `ci-reduce-actions-minutes`.
