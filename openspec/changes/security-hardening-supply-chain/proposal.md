## Why

The repository is public and the first two hardening phases are verified (secret scanning, push protection, approval of every external contributor's workflows, read-only workflow token, ruleset `protect-main` requiring a pull request and the checks `backend`, `frontend` and `privileges`). What remains open is the supply chain and the disclosure channel:

- Third-party actions are referenced by movable tags (`actions/checkout@v4`, `astral-sh/setup-uv@v5`, `actions/setup-node@v4`): a moved tag changes the code that runs in CI without any review.
- Dependabot security updates are `disabled` in the repository; `pip-audit` and `npm audit` are non-blocking steps that nobody is notified about.
- There is no static analysis of the code (no CodeQL, no equivalent).
- There is no `SECURITY.md`: a public repository has no stated way to report a vulnerability.

The repository may become private later, and several GitHub features are free only while it is public. This change chooses controls that are free and, where possible, portable, and records what stops being free.

## What Changes

Planning only at this stage. When implemented, the change adds:

- **Actions pinned by commit SHA** in `.github/workflows/ci.yml` (and in any new workflow), each with a version comment. File-based, free, portable to private repositories.
- **`.github/dependabot.yml`** keeping the pinned actions up to date (ecosystem `github-actions`) and configuring how dependency updates are opened (grouping, weekly schedule, open-PR limit) so the Actions usage stays small. **Dependabot security updates** are switched on in the repository settings (a setting, not a file; needs explicit authorisation at implementation time).
- **CodeQL** as an advanced-setup workflow `.github/workflows/codeql.yml` (languages Python and JavaScript/TypeScript, no build), on `pull_request`, push to `main` and a weekly schedule, with job-level `security-events: write` only. **Free only while the repository is public**; a documented fallback exists for the private case.
- **`SECURITY.md`** in English: supported version, how to report privately, what is and is not in scope, no promised response times.
- Tests that parse these files, a documentation update (`docs/development_guide.md`, `docs/technical-debt.md`) and a public-to-private strategy table.

Not changed: the jobs and check names `backend`, `frontend` and `privileges`, the ruleset `protect-main`, the audit steps (they stay non-blocking), secrets, billing, standards and skills.

## Capabilities

### New Capabilities
- `repository-security`: supply-chain and disclosure controls of the repository (pinned actions, dependency update automation, static analysis, vulnerability-reporting policy).

### Modified Capabilities
None. The existing `continuous-integration` requirements are not rewritten here, so this change does not collide with the paused `ci-reduce-actions-minutes`, which modifies one of them.

## Impact

- Files: `.github/workflows/ci.yml` (only the `uses:` lines), new `.github/workflows/codeql.yml`, new `.github/dependabot.yml`, new `SECURITY.md`, `backend/tests/unit/` (new test file), `docs/development_guide.md`, `docs/technical-debt.md`.
- GitHub settings changed only with separate, explicit authorisation: Dependabot security updates, private vulnerability reporting, optionally "require actions pinned to a full-length commit SHA". Nothing is changed by this planning step.
- Cost: 0 while public (standard runners, no paid feature). Dependabot and CodeQL pull requests and runs use standard runners. No payment method, licence or external billable service is involved.
- Interaction with `ci-reduce-actions-minutes` (paused, uncommitted): both edit `ci.yml` and `backend/tests/unit/test_ci_workflow.py` in different regions; see D-S7.
- New pull requests from Dependabot: bounded by the open-PR limit; they run the existing required checks.
