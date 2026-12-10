# Discard decision: `ci-reduce-actions-minutes`

Status: **DISCARDED, not implemented** (decision of the owner, 2026-12-09).

## Decision

Keep the current CI exactly as it is: the `push` and `pull_request` triggers, the required checks `backend`, `frontend` and `privileges`, and the existing protections (ruleset `protect-main`, SHA pinning required). No workflow, test, documentation or specification is changed by this change.

## What this closure does and does not do

- The 13 tasks of `tasks.md` stay **unchecked**: none was done. Nothing is reported as completed.
- The delta spec `specs/continuous-integration/spec.md` is **not synced**: the change is archived with `--skip-specs`, so `openspec/specs/continuous-integration/spec.md` keeps its current requirements. The CI does not behave as the delta describes (one run per commit of a pull request, cancellation of obsolete runs).
- The local, uncommitted experiments of the owner (`.github/workflows/ci.yml`, `backend/tests/unit/test_ci_workflow.py` on branch `feature/ci-reduce-actions-minutes`) are not part of this archive and were not touched.

## Grounds

1. **Benefit no longer justifies the risk.** The change was written when the repository was private and the monthly free quota of Actions minutes had run out. The repository is now public, and runs on a public repository do not consume the paid quota, so there is no monetary saving to obtain.
2. **Remaining benefit is only speed and fewer duplicate runs.** In a recent sample of runs about 35 % were duplicates (a `push` run and a `pull_request` run for the same commit). That is a convenience, not a cost.
3. **Risk of touching the CI.** Changing the triggers affects the required status checks of `protect-main` and the flow used to merge (pinned head SHA, checks on the current head). A branch without a pull request would stop having CI. The owner prefers to keep the behaviour that is verified and working.
4. **Compatibility.** The change would have to be re-based on the current `ci.yml`, which now pins every action to a commit SHA (`sha_pinning_required`). Its draft, written against the old tag-based file, would need rework.

## Conditions to reconsider

Open a new change (do not reopen this one without first revising it with `/opsx:update`) if any of these happens:

- the repository becomes private again, or Actions minutes start to be billed;
- the number of duplicate runs causes real delays, queueing or failures that block merges;
- the owner decides to accept that branches without a pull request have no CI (D-C3).

Before any such change, re-measure the runs and re-check them against the required checks, the SHA pinning rule and the current `ci.yml`.

## Evidence reused

- `design.md` (measurements of 2026-11-22, alternatives A to F, decisions D-C1 to D-C4).
- `reports/_failing_run.txt` (red run of the first test attempt, kept as it was).
- The read-only evaluation of 2026-12-09 (duplicate share of recent runs, public-repository billing, compatibility with SHA pinning and `protect-main`).
