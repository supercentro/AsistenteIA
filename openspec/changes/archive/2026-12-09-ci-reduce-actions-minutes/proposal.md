# Proposal

> **Status: DISCARDED (2026-12-09), by decision of the owner. Not implemented.** The current CI (triggers `push` and `pull_request`, required checks, protections) stays as it is. Reasons and conditions to reconsider: `reports/discard-decision.md`. The text below is the plan as it was proposed and is kept unchanged.

## Why

The CI consumes about 18 billable minutes per run (backend 7, privileges 7, frontend 4) and runs **twice** for every commit of a branch with an open pull request: once for the `push` and once for the `pull_request`. In the last 200 runs (2026-10-28 to 2026-11-22) 84 of 116 commits had both runs, and the free monthly quota of the account (and then the budget of USD 5) ran out. Explore (2026-11-22) measured the runs and found that halving the duplicates is enough to fit the free quota again without removing any check; caches were measured and are worth little.

## What Changes

Workflow-level changes only, proposed and **not applied** until the owner approves (D-C1 to D-C4 in `design.md`):

- **Remove the duplicate**: `push` only on `main` (the validation after the merge stays) and `pull_request` for every pull request, which validates the merge result.
- **Cancel obsolete runs**: a concurrency group per pull request or branch with `cancel-in-progress`, and never for `main`.
- Keep the three jobs, every step, every threshold and every gate exactly as they are.
- Out of scope: caches (the measured gain is under one minute per run), skipping jobs by path (several tests read `docs/`), splitting or merging jobs, changing the privilege gate, a self-hosted runner, making the repository public.

## Capabilities

### New Capabilities
<!-- None. -->

### Modified Capabilities
- `continuous-integration`: the requirements "CI runs quality gates on push and pull request" and "Database privilege tests are a mandatory gate" say when the gates run: on every pull request and on every push to `main`, with one run per commit of a pull request.

## Impact

- Files (when implemented): `.github/workflows/ci.yml` (the `on:` block and a `concurrency:` block), `docs/development_guide.md` (the sentence that says "on every push and Pull Request").
- No change to code, tests, jobs, secrets or dependencies. No change to the names of the checks (`backend`, `frontend`, `privileges`).
- Estimated saving: about 46 % of the runs (200 to about 108 in the observed period), about 50 % with the cancellations; see `design.md`.
