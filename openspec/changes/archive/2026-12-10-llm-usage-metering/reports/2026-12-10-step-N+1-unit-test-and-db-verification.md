# Step N and N+1: unit and integration tests, database state (2026-12-10)

All in disposable containers; no persistent database was migrated or touched.

| check | result | on which version |
|---|---|---|
| ruff check, ruff format --check, `mypy --strict app tests` | clean | final |
| unit suite | 2498 passed, 11 skipped, 2 xfailed | final |
| integration, `not role_bound and not realmodel` | 1372 passed | before the review fixes |
| integration of metering, chat and chat errors | 32 passed | final |
| full job `privileges`, nine steps on two fresh clusters | privilege unit 155, role-bound 466, roles mode 546, browser 2 and 5; 0 failed, 0 skipped | final |

Existing assertions changed on purpose: the head revision (0011 to 0012) in three tests; the privilege matrix, inventory, rendered grants and deletions (the command-line role gains SELECT and DELETE on the new table only); the CLI env example (four optional settings, asserted to be commented out).

Database state: after the integration suite the application database of the disposable cluster had no table; every disposable cluster was destroyed.

TDD evidence: `_failing_run_capture_and_report.txt`, `_failing_run_integration.txt`, `_failing_run_review_fixes.txt`. Mutation checks: `_mutation_checks.txt` (six of six killed).

## Final run before the Pull Request (2026-12-10)

On the version to be committed (it supersedes the "on which version" column above); only this report changed afterwards.

- ruff check, ruff format --check, `mypy --strict app tests`: clean. Unit: 2500 passed, 11 skipped, 2 xfailed.
- Complete integration, `not role_bound and not realmodel`: 1373 passed.
- Job `privileges`, nine steps on two fresh clusters: 155, 466, 546, 2 and 5; 0 failed, 0 skipped.
- Browser flow with metering on: 2 and 5 pass; the report and the purge ran under the command-line role.
- `openspec validate --all --strict`: no failure.
