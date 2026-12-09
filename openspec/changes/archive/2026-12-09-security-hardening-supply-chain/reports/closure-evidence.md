# Closure evidence - security-hardening-supply-chain

Read-only evidence collected on 2026-12-09 with the GitHub API and `gh`; no setting was changed by this closure. Cost: USD 0 (public repository, standard runners, no paid feature).

## Pull requests of the change and its follow-up (all squash-merged, all with `backend`, `frontend` and `privileges` required)
| PR | Merge commit | What |
|---|---|---|
| #61 | 4e234ff | The change: SHA pins, `dependabot.yml`, `codeql.yml`, `SECURITY.md`, tests, docs |
| #67, #65, #66 | 95e393d, b0d84f6, b8d573c | Dependabot security updates (cross-spawn, react-router, filelock) |
| #63, #62, #64 | f818f97, 195c784, 0fb838a | Dependabot version updates of the pinned actions (checkout 7.0.1, setup-node 7.2.0, setup-uv 10.4.2), each rebased on the current `main` before merging |
| #68, #69 | 964365c, 8ab3aa0 | Separate change `fix-open-fds-race` (a flaky test helper found while merging #66), unrelated to the controls |

## Task 3.7 - remote validation
- Pull request #61 and its merge: `backend`, `frontend` and `privileges` passed with the pinned actions; CodeQL (`analyze` for Python and JavaScript/TypeScript) ran and passed on the pull request and on `main`.
- The design flagged one untested risk: the SARIF upload of `analyze` for Dependabot pull requests (read-only token). It is now observed: `analyze (python)`, `analyze (javascript-typescript)` and `CodeQL` passed on the Dependabot pull requests #62, #63 and #64 and on #65 to #67.
- `protect-main` lists exactly `backend`, `frontend` and `privileges` (checked after each merge).

## Task 3.8 - baseline comparison (`reports/baseline-settings.txt` against `reports/final-settings.txt`)
- Ruleset `protect-main`: the serialised object is byte-identical (same MD5 of the line); active, no bypass actors, rules `deletion`, `non_fast_forward`, `pull_request` (0 approvals), `required_status_checks` (`backend`, `frontend`, `privileges`, not strict).
- Unchanged: secret scanning `enabled`, push protection `enabled`, fork-PR approval `all_external_contributors`, workflow token `read` and no approval of pull requests by workflows, public visibility.
- Differences, each authorised separately by the owner: `dependabot_security_updates` `disabled` -> `enabled`; private vulnerability reporting `false` -> `true` (the channel named in `SECURITY.md`); `sha_pinning_required` `false` -> `true` (D-S9, enabled on 2026-12-09 after every `uses:` of `main` was a SHA with a version comment). No phase 1 or 2 protection changed: the stop rule was not triggered.

## Task 3.9 - settings and first results
- Dependabot security updates enabled: the first pull requests (#65 to #67) arrived at once and were integrated one by one. Alerts fixed: cross-spawn (1 critical, 2 high), react-router (2 high), filelock (30 low or medium). One alert stays open: `minimatch` (low, development only); Dependabot reports `security_update_not_possible` because a conflicting dependency caps the version. It does not block anything.
- Private vulnerability reporting enabled before `SECURITY.md` was merged, as the task required.
- "Require actions pinned to a SHA" enabled; `ci.yml` and `codeql.yml` of `main` comply, `test_repository_security` guards it, and Dependabot's action pull requests already carry SHAs.

## Limits (not claimed)
- One green run per pull request and per push; no long history of runs.
- The Dependabot job for `minimatch` fails on each push to `main` while the alert is open (a bot job, not the repository CI).
- Billing was not visible to the assistant: the owner confirms the USD 0 of Dependabot there.
- `ci-reduce-actions-minutes` (paused, uncommitted) is based on the workflow with movable tags; resuming it needs a reconciliation with the pins, and a branch with a tag cannot run now that Require SHA is on.
