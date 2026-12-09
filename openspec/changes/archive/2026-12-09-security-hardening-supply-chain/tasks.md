# Tasks

> Proposal prepared 2026-12-08, approved (D-S1 to D-S9) and implemented in #61 (4e234ff); the settings tasks (3.7 to 3.9) were closed on 2026-12-09 with the evidence in `reports/closure-evidence.md` and archived in a documentation-only pull request. Follows `docs/openspec-tasks-mandatory-steps.md`. Start from `main`, never from `feature/ci-reduce-actions-minutes`.

## 0. Branch

- [x] 0.1 Step 0: create the branch `feature/security-hardening-supply-chain` from `main` before any change, **in a clean worktree from `origin/main`** so the paused `ci-reduce-actions-minutes` work, the ledger and the untracked local files stay out of the diff. Merge only through a Pull Request
- [x] 0.2 Baseline: read-only snapshot (`gh api` GET) of the repository settings, the ruleset `protect-main`, Actions permissions and fork approval, saved in `reports/` with its SHA-256; no secret or personal data in it

## 1. Tests first

- [x] 1.1 Add `backend/tests/unit/test_repository_security.py` that parses the workflows, `dependabot.yml` and `SECURITY.md` and fails if: a non-local `uses:` is not a 40-hex SHA with a version comment; any workflow uses `pull_request_target` or `secrets.`; `dependabot.yml` is missing, lacks `github-actions`, a weekly schedule, grouping or an open-PR limit; `codeql.yml` is missing, lacks the languages, the triggers or the job-level `security-events: write`, or gives write permissions at workflow level; `SECURITY.md` is missing, lacks the sections of the spec, or contains an e-mail address; the jobs `backend`, `frontend` and `privileges` change names or lose `continue-on-error`/permissions
- [x] 1.2 Run it in the throwaway container before any change and record the failing run in `reports/`

## 2. Implementation

> Implemented on 2026-12-08 and merged in #61: one commit per control (tests, SHA pinning, `dependabot.yml`, `codeql.yml`, `SECURITY.md` and docs) so each can be reverted alone; the file set of each control is in `reports/rollback-check.md`.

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
- [x] 3.7 Remote validation: #61 passed `backend`, `frontend` and `privileges` with the pinned actions, CodeQL ran and passed on the pull request, on `main` and on the Dependabot pull requests (#62 to #67); `protect-main` still lists exactly the three checks. Evidence in `reports/closure-evidence.md`
- [x] 3.8 Baseline repeated after the merge (`reports/final-settings.txt`) and compared with 0.2: the ruleset is byte-identical and phase 1 and 2 protections are unchanged; the only differences are the three settings authorised separately (3.9). No stop condition
- [x] 3.9 Settings enabled with separate authorisation and verified by reading: private vulnerability reporting (before `SECURITY.md` merged), Dependabot security updates (first pull requests #65 to #67; 35 alerts fixed, 1 low `minimatch` open) and "require actions pinned to a SHA" (2026-12-09, D-S9). No long-term stability is claimed

> Open decisions: D-S1 to D-S9. Not in this change: paid features, required CodeQL, version updates of uv/npm/docker, the private-repository scanner (D-S6), `ci-reduce-actions-minutes`.
