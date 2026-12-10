# Design

> **Status: DISCARDED (2026-12-09), by decision of the owner. Not implemented.** D-C1 to D-C4 were never approved and are closed without a decision to apply; the workflow was never changed. See `reports/discard-decision.md`. The measurements below were taken on 2026-11-22 while the repository was private.

Written after Explore (2026-11-22). Nothing is implemented; the workflow is untouched.

## Measurements (GitHub API, runs of `ci.yml`)

| Measure | Value |
|---|---|
| Billable minutes of one run (each job rounds up to a minute) | backend 385 s = 7, privileges 361 s = 7, frontend 216 s = 4: **18 min** |
| Runs analysed | 200 (2026-10-28 to 2026-11-22), 116 distinct commits |
| Commits with both a `push` and a `pull_request` run | **84** |
| Commits with only a `push` run | 32 (24 on `main` after a merge, 8 on a branch before its pull request) |
| Pushes to `main` | 24 |
| Branch pushes that arrived less than 10 minutes after the previous one | 9 |
| Runs that failed without starting (billing block, no minutes consumed) | 21 |
| Steps over 20 s | frontend coverage 107 s and Playwright 48 s and browser install 21 s; privileges roles-mode tests 226 s and role-bound suites 92 s and containers 20 s; backend integration tests 298 s and unit tests 45 s |
| Branch protection and rulesets | not available (private repository on the free plan): there are no required checks to break |

## Alternatives

| | Alternative | Saving | Risk |
|---|---|---|---|
| A | `push` only on `main`, `pull_request` for the rest | 84 of 200 runs: **-42 %** (200 to 116; the 8 branch-only pushes also stop running: 108, **-46 %**) | A branch without a pull request has no CI; solved by opening the pull request (a draft one is enough) |
| B | Concurrency per pull request or branch, `cancel-in-progress` except `main` | about 9 more runs: **-4 %** | A cancelled run reports "cancelled" for an old commit; the newest commit always runs to the end |
| C | Caches: `enable-cache` of `setup-uv`, Playwright browsers, container images | **under 1 minute of 18** (installs of dependencies are below 20 s per step) | Cache keys to maintain; gain is rounded away by the per-job rounding in most jobs |
| D | `paths-ignore` for documentation | variable | **Rejected**: contract and model tests read `docs/` (`api-spec.yml`, models), and `check:api-types` depends on `api-spec.yml`; a skipped workflow also leaves required checks pending once protection exists |
| E | Merge or split jobs, fewer test runs | none or negative | Splitting adds rounding; the privilege gate must keep re-running the API tests under the production roles |
| F | Self-hosted runner, public repository | see the earlier reports | Out of scope here |

Recommendation: **A and B together**; C and D are not worth their cost or risk now.

## Details that matter

- **Which trigger to keep**: `pull_request` tests the merge of the branch with `main`, which is closer to what will land; `push` to `main` stays as the validation after the merge (the owner's requirement). A pull request from a branch that is behind `main` is validated against the current `main`.
- **Concurrency group for `main`**: GitHub keeps only one *pending* run per group and cancels the older pending ones even with `cancel-in-progress: false`; to validate every merge to `main`, its group must be unique per commit (`github.sha`). Proposal: `group: ci-${{ github.event_name == 'push' && github.sha || github.ref }}` and `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`. For a pull request `github.ref` is `refs/pull/N/merge`, one group per pull request.
- **Branch-only pushes**: they stop running; the documentation tells to open a pull request (a draft one) to get the CI. The step "squash merge pinned to the verified head SHA" of the current practice is unchanged.
- **No check is touched**: same jobs, steps, thresholds, `continue-on-error` of the audits and permissions. The names `backend`, `frontend` and `privileges` stay, so protection rules, if one day enabled, keep working.
- **Billing note**: with A and B the observed period would need about 108 runs, about 1 950 billable minutes, which fits the free quota of 2 000 minutes per month of a private repository on the free plan, with little margin (the quota is monthly; the period was 26 days). The USD 5 budget stays as a margin, and the owner should check the real consumption in Billing.

## Validation plan (once implemented)

1. The pull request that changes the workflow: it must show **one** run per commit (event `pull_request`), the three jobs green and the same steps as before (compare the step lists with a previous run).
2. After the merge: the push to `main` runs the three jobs.
3. Push two commits within a minute to a test branch with a pull request: the first run is cancelled, the second completes.
4. Rollback: revert the commit; no state is stored.

## Decisions pending the owner

- **D-C1**: approve alternative A (push only on `main`).
- **D-C2**: approve alternative B (cancel obsolete runs, never on `main`).
- **D-C3**: confirm that branches without a pull request may go without CI.
- **D-C4**: caches stay out of this change (recommended).
