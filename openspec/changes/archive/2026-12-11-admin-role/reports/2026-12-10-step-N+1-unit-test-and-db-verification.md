# Step N and N+1: tests and database (2026-12-10, final run 2026-12-11)

Disposable containers only; fictitious data; no persistent database touched.

## Final run over one version (2026-12-11)

One phase at a time, with a memory limit per container. The same fingerprint of the files of this change (reports and tasks excluded), `307a3030e203f088`, was recorded by every phase.

| check | result |
|---|---|
| ruff, ruff format, `mypy --strict app tests` | clean |
| unit suite | 2501 passed, 11 skipped, 2 xfailed |
| complete integration, `not role_bound and not realmodel`, with coverage | 1442 passed; coverage of `app` from this suite alone 78%; no table left in the application database |
| job `privileges`, every step including the browser flow | 1240 executed: privilege unit 155, role-bound 469, roles mode 609, browser main flow 2, browser authentication 5; 0 failed, 0 skipped |
| frontend lint, format, types, API types, build | passed |
| frontend unit with coverage | 943 passed, 1 skipped; 97% statements |
| `npm run test:e2e` | 47 passed, 11 skipped |
| `openspec validate --all --strict` | no failure |

After that run only `docs/base-standards.md` §8 and `docs/lessons-learned.md` changed (fingerprint `56e394722fc2e232`). Re-run for them: ruff, format, `mypy --strict`, the unit suite (2501 passed, 11 skipped, 2 xfailed) and `openspec validate --all --strict` (42 passed). The other checks were not repeated locally; CI runs them on the pull request.

## Frontend: one failed run, and why

The first run of the day failed 4 of 944 tests, in four files this change does not edit: two exceeded the 5 s test timeout and two did not find an element in time. The container saw 16 CPUs with a 3 GB limit. The whole phase was repeated limited to 4 CPUs (as on the CI runner), with the same tests and timeouts, and passed. Cause by inference: contention between test workers. No test or timeout was changed.

## Earlier failures, now closed

The run of 2026-12-10 had 2 integration failures and 1 roles-mode failure: two tests used `'admin'` as an example of an **invalid** role value, which is now valid. Their value is `'superuser'`; both suites pass above.

## Dependency audit (non-blocking in CI)

No dependency or lock file is changed. `pip-audit` reports 4 advisories for `orjson` 3.13.0 (pinned in `uv.lock`, present before this change) and some for `filelock` 4.2.4, which is only in the local test image (`uv.lock` pins 4.3.0); `torch` could not be audited. `npm audit`: 1 low (`minimatch`, development tooling).

## Changed assertions and TDD

Assertions changed on purpose: head `0012` to `0013` (three tests); those two example values; the route and CLI coverage tables.

TDD evidence: `_failing_run_backend.txt`, `_failing_run_frontend.txt`. Mutation checks: `_mutation_checks.txt` (seven of seven killed).
