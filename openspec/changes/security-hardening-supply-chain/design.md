## Context

Verified read-only on 2026-12-08 (GitHub API): public repository; secret scanning and push protection `enabled`; fork-PR approval `all_external_contributors`; default workflow token `read`; ruleset `protect-main` active with no bypass actors (`deletion`, `non_fast_forward`, `pull_request` with 0 approvals, required checks `backend`, `frontend`, `privileges`, not strict); `dependabot_security_updates` `disabled`; `sha_pinning_required` `false`. `ci.yml` uses three third-party actions by tag. There is no `dependabot.yml`, `codeql.yml`, `SECURITY.md` or `CODEOWNERS`. Ecosystems present: `backend/uv.lock` (uv), `frontend/package-lock.json` (npm), two Dockerfiles, the service image `pgvector/pgvector:0.8.7-pg15` in `ci.yml`.

Constraint of the owner: free features only, portable between public and private where possible, no paid service or billing change, `ci-reduce-actions-minutes` stays paused and intact, no implementation in this step.

## Goals / Non-Goals

**Goals:** pin actions; keep the pins and dependencies current with bounded noise; static analysis; a disclosure policy; a documented public-to-private strategy; keep the three required checks and `protect-main` exactly as they are.

**Non-Goals:** paid GitHub Advanced Security / Secret Protection / Code Security; Copilot Autofix and AI detection; larger runners; external scanners that bill; changing the ruleset; making `pip-audit`/`npm audit` blocking; editing standards or skills; resuming `ci-reduce-actions-minutes`.

## Availability and cost: public now, private later

"Free" below comes from GitHub's documentation read on 2026-12-08, not from a test on a private repository. Anything marked **verify** must be checked against the live documentation before relying on it after privatising.

| Control | Public + GitHub Free (now) | Private + GitHub Free (future) | Portable? |
|---|---|---|---|
| Pin actions by SHA (file) | Free | Free | **Yes** (a file) |
| "Require SHA pinning" setting | Free | Free (verify) | Yes |
| `dependabot.yml` version updates | Free | Free; its runs count against included Actions minutes (verify quota) | **Yes** |
| Dependabot alerts and security updates | Free | Free (verify) | **Yes** |
| `SECURITY.md` | Free | Free; shown only to people who can see the repo | **Yes** (a file) |
| Private vulnerability reporting | Free | Public-repository feature (verify) | No |
| CodeQL / code scanning | Free | **Needs paid GitHub Code Security** | **No** |
| Secret scanning + push protection (phase 1) | Free | **Needs paid Secret Protection** | **No** |
| Rulesets / branch protection (phase 2) | Free | **Not on Free private repos; needs a paid plan** (verify) | **No** |
| Standard runners | Free, unlimited | Included quota, then billed | No |

**Consequence of going private:** the three controls of phases 1 and 2 and CodeQL are the ones that would stop working or become paid. Dependabot, the SHA pins and `SECURITY.md` keep working. The ruleset loss matters most, because "merge only through a PR with green checks" would then rest on discipline, not on the platform.

## Decisions (pending approval)

**D-S1 Pin by SHA, with version comment, resolved at implementation time.** The SHAs are looked up then with the GitHub API from the release tag and recorded in the report; none is written from memory. Alternative: leave tags. Rejected: a moved tag runs unreviewed code in a job that holds the repository token. Recommendation: **pin all three actions and every new one**.

**D-S2 Dependabot scope.** (A) Only `github-actions` in `dependabot.yml`, plus the repository setting for security updates on uv and npm (security updates need no file). (B) Also version updates for uv, npm and docker. Recommendation: **A**. B produces weekly noise on a one-person project and each PR runs the three jobs (long `privileges`). The ecosystems stay out of the file until the owner wants version updates; the setting still opens security PRs. Open check: that Dependabot reads `backend/uv.lock` at the pinned uv version (**verify** with the first alert).

**D-S3 Volume control.** `schedule: weekly`, one group `actions` for the minor and patch updates (`update-types`; a major version arrives as its own pull request, so one breaking major cannot block the rest; the pins are several majors behind, so the first pull requests will be majors, read one by one), `open-pull-requests-limit: 3`. Dependabot PRs run the required checks with a read-only token and no secrets (the workflow uses none), so a malicious dependency cannot reach a secret through them.

**D-S4 CodeQL: advanced setup (workflow file) instead of "default setup".** The file is reviewable, versioned, tested by the same parser as `ci.yml` and shows the cost and triggers. Default setup is a repository setting, not portable and invisible in the code. Triggers: `pull_request`, `push` to `main`, weekly `schedule`; build mode `none`; query suite `default` (alternative `security-extended` is noisier). Recommendation: **advanced setup, default suite**. It does not replace the Ruff `S` rules or the existing audits; it is another signal.

**D-S5 CodeQL is NOT a required check initially.** Making it required changes `protect-main`, and a fork PR cannot upload results. It is observed for a few PRs first; a later, separate decision may require it.

**D-S6 Private-repository fallback for static analysis.** If the repository becomes private, CodeQL stops being free. The fallback is a pinned, open-source scanner run in a standard-runner job (candidates: Semgrep OSS rules, Bandit through Ruff `S` rules, `eslint-plugin-security`). It is described here and **not implemented now**; adopting it would be a new change.

**D-S7 Order against `ci-reduce-actions-minutes`.** Both touch `ci.yml` (that change edits `on:` and `concurrency:`; this one edits `uses:` lines) and `backend/tests/unit/test_ci_workflow.py`. The regions differ, so a textual conflict is unlikely, but both change the same test file. This change must start from `main`, not from the paused branch, and the paused work stays untouched. If both are ever implemented, rebase the second one on the first and re-run the workflow tests. This change also adds a push trigger for CodeQL: it SHALL use the same shape (`push: branches: [main]` plus `pull_request`) so that the CI duplication that change removes is not recreated.

**D-S8 `SECURITY.md` content and channel.** English (technical artifact standard). Supported version: the `main` branch only. Channel: GitHub private vulnerability reporting, enabled in the settings at implementation time (separate authorisation). No personal e-mail (privacy rule), no response-time promise, scope = this repository's code and workflows, out of scope = third-party services and the Gemini API. States that the project processes fictitious data only. If the owner prefers an e-mail address, the owner supplies a dedicated one.

**D-S9 Settings are not changed by the files.** Three settings need an explicit authorisation when implementing: Dependabot security updates, private vulnerability reporting and (optional) the "require actions pinned to a SHA" policy. The last one blocks any workflow that uses a tag, including future ones; recommendation: enable it only after the pins are merged and verified.

## Risks / Trade-offs

- **A bad SHA breaks CI** (typo, wrong tag, a SHA of a fork commit). Mitigation: resolve each SHA with the API, verify it is on the action's release, run the workflow on a pull request and compare the three checks with the run before.
- **Pinning moves the trust to Dependabot's PRs.** A human must read each one. They are grouped and limited; nothing is auto-merged.
- **CodeQL adds minutes and alerts.** Free while public; with `main`-only plus PR triggers the run count is bounded. False positives are triaged as alerts, never silenced with a blanket suppression.
- **Fork and Dependabot PRs have a read-only token**, so the SARIF upload of `analyze` may fail or be skipped for them. This was **not tested**; verify it at the first Dependabot pull request. The job is not required, so merging is not blocked (D-S5).
- **If the repository becomes private, `codeql.yml` must be deleted in the same step** (it would fail on every pull request and every week); see D-S6 for the fallback.
- **The test checks the shape of the version comment, not that it matches the SHA**; the match is verified online and recorded in `reports/action-shas.txt`.
- **The ruleset has no bypass actor and `strict` is off.** Unchanged by this change; recorded in the report as a known property.
- **Privatising loses the platform enforcement of phases 1, 2 and CodeQL.** Recorded in `docs/technical-debt.md` as a residual risk with the fallback of D-S6.
- **`pip-audit` / `npm audit` stay non-blocking.** Alerts from Dependabot are an addition, not a gate.

## Reversibility and rollback (owner condition of 2026-12-08)

**Principle.** The unit of rollback is a control's **files plus its own tests** (the new tests assert that each control exists, so a revert PR deletes the tests of the control in the same pull request; otherwise the required job `backend` would be red). Each control is its own commit and can be reverted alone with `git revert <commit>` in a pull request, without touching the others, the phase 1 and 2 protections (`protect-main`, secret scanning, push protection, fork approval), `openspec/` or SpecBoot. Implementation happens in a **clean worktree created from `origin/main`**, so the paused `ci-reduce-actions-minutes` work, the ledger and the untracked local files are never in the diff. Five commits, in this order: (1) tests, (2) SHA pinning, (3) `dependabot.yml`, (4) `codeql.yml`, (5) `SECURITY.md` plus docs. Nothing is squashed across controls inside the PR; if the PR is squash-merged, the revert is done by a new pull request that restores the files of one control from the previous `main` commit, and the report lists the file set of each control so that is mechanical.

**Rollback per control** (every step goes through a pull request with the three required checks; none is executed without the owner's approval):

| Control | Minimal rollback | Side effects outside the files | Residual after rollback |
|---|---|---|---|
| SHA pinning | Restore the `uses:` lines of `ci.yml` to the previous tags and restore the old `test_every_action_is_pinned_to_a_version` of `test_ci_workflow.py`; remove the pin test of `test_repository_security.py` (2 tests). The revert PR validates itself, because a `pull_request` run uses the workflow of the PR. | If "require actions pinned to a SHA" was enabled (D-S9), it must be switched off **first**, or a workflow with a tag cannot run. Owner action, settings. | None |
| Dependabot | Delete `.github/dependabot.yml` and `test_dependabot_is_declared_and_bounded`; close the open Dependabot PRs; switch the setting off. | The setting is an owner action. Alerts already raised stay visible. | Closed PRs and alerts remain as history |
| CodeQL | Delete `.github/workflows/codeql.yml` and `test_codeql_is_declared_with_least_privilege`, `test_codeql_is_not_a_job_of_the_required_checks`. It is not a required check (D-S5), so `protect-main` is not edited. | Code-scanning alerts and analyses remain in the Security tab; deleting analyses is optional and an API call by the owner. | Alerts remain until dismissed |
| `SECURITY.md` | Delete the file and `test_security_policy_has_its_sections_and_no_personal_data`; switch private vulnerability reporting off. | **Once public it may be cached or indexed**; a report already received stays in the advisories. | Published text cannot be recalled |

**Baseline before any change, evidence kept in `reports/`.** A read-only snapshot (`gh api` GET) of the repository settings, the ruleset `protect-main`, Actions permissions and fork approval, saved with its SHA-256, plus the failing run of the tests, the tag-to-SHA table and the remote run ids. After each merge the snapshot is repeated and compared; any difference in phases 1 and 2 is a stop condition.

**Stop rule.** If a major problem appears (a required check is missing or red for a reason not in the diff, a difference in the ruleset or in the phase 1 and 2 settings, a SHA that cannot be verified, a Dependabot or CodeQL run that behaves unexpectedly, a leak of a secret or personal data), implementation stops, the evidence is preserved untouched (reports, run ids, snapshots, local branch), and the **minimal** reversal is proposed to the owner. Investigating and fixing inside the approved scope is allowed; **no rollback that affects `main` or a GitHub setting is executed without the owner's approval.**

**Risks that could prevent a safe reversal** (reported, not hidden):

1. **The ruleset has no bypass actor.** If a merged change broke the three required checks in a way a PR cannot fix, the only emergency path is the owner editing or disabling `protect-main` in the settings. Mitigation: the revert PR carries the previous workflow and validates itself; the SHAs are verified on a pull request **before** the merge.
2. **"Require pinned SHA" couples a setting to the files** (see the table): switch it on only after the pins are on `main` and verified, and off first on rollback.
3. **Squash merge** makes the PR a single commit on `main`; per-control revert then needs a file-level restore, not `git revert` of a sub-commit.
4. **Published content is irreversible** (`SECURITY.md`, the history, the Security tab).
5. **Dependabot PRs and CodeQL alerts created after the merge** are state in GitHub, not in the repository: reverting the files does not erase them.
6. **A revert PR itself runs the CI**; if GitHub Actions is unavailable, `main` cannot receive it until it returns.

## Migration Plan

1. Branch `feature/security-hardening-supply-chain` from current `main` (not from the paused branch).
2. Tests first, then files, then one pull request. The required checks must be green.
3. After the merge, with separate authorisation: enable Dependabot security updates and private vulnerability reporting; observe the first Dependabot and CodeQL runs.
4. Rollback: per control, as in "Reversibility and rollback"; it never runs without the owner's approval when it affects `main` or a GitHub setting. Nothing in the data or the application changes.

## Open Questions

Answered by the decisions D-S1 to D-S9; the owner approves or changes each one before implementation. Items marked **verify** are documentation-based and are re-checked at implementation time.
