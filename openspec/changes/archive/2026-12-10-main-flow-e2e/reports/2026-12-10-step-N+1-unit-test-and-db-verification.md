# Step N+1: unit and integration tests, database state (2026-12-10)

All in disposable containers; the owner's compose stack and databases were not started or touched.

| check | result | on which version |
|---|---|---|
| ruff check, ruff format --check, `mypy --strict app tests` | clean | final code |
| unit suite | 2458 passed, 11 skipped, 2 xfailed | final code |
| integration suite (`not role_bound and not realmodel`) | 1360 passed, 461 deselected (10 min) | before the review fixes, which touch no integration test and no product code |
| full job `privileges`, nine steps on two fresh clusters | green: privilege unit 153, role-bound 461, roles mode 540, browser main flow 2, authentication 5; 0 failed, 0 skipped | **before** the review fixes |
| step `browser-flow`, five consecutive runs, a fresh cluster each | 5 of 5, 7 passed each, 34 to 37 s | final code |
| full job `privileges` again on the final code | **no result**: the session ran out of memory and stopped capturing it; not restarted | final code |

Database state: after the integration suite the application database of the disposable cluster had no table. The browser runs leave fictitious rows in their cluster, which is destroyed after each run.

Step N+2 (curl): not applicable, no endpoint was added or changed. The flow calls the existing endpoints from the browser and checks the 403 of a denied question.

TDD evidence: `_failing_run_gate_and_entry_point.txt`, `_failing_run_review_fixes.txt`.
