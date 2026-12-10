# Final verification and stability of the job `privileges` (task 3.7), 2026-12-10

## Final MUST gates before publishing, on the published code (`9f6ce98`)

ruff, ruff format, `mypy --strict app tests`, 2458 unit tests, frontend lint, format, types and API types, `openspec validate --all --strict`. Integration (1360) and the full gate in local containers had run before the review fixes; the full gate then ran on GitHub on the published code.

## Consecutive green executions of the job on GitHub Actions

Pull request #73, head `9f6ce98`, then its squash merge `a71916d` on `main`. None failed; none was retried after a failure.

| run | event | attempt | job duration |
|---|---|---|---|
| 48588228306 | pull_request | 1 | 346 s |
| 48588207712 | push | 1 | 371 s |
| 48588228306 | pull_request | 2 | 428 s |
| 48588207712 | push | 2 | 390 s |
| 48588228306 | pull_request | 3 | 316 s |
| 48597589433 | push to `main` | 1 | 379 s |

Each one: browser main flow 2 of 2, authentication 5 of 5, 0 failed, 0 skipped; 1163 tests in the gate. `backend`, `frontend` and CodeQL green on the merge commit.

All six ran on one day: they do not rule out a later failure of a package or browser download.
