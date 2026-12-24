# Unit and integration tests, database state (task 8.1)

Disposable `pgvector/pgvector:0.8.7-pg15` on its own Docker network; the owner's stack and database were not used.

| Where | Command (from `backend/`) | Result |
|---|---|---|
| Linux container | `python -m pytest tests/unit` (after the last change) | 3268 passed, 11 skipped, 23 deselected, 1 xfailed |
| Linux container | `python -m pytest tests/integration -m "not role_bound and not realmodel"` | 1868 passed, 564 deselected |
| Windows host | unit | 3 failed, 3130 passed, 124 skipped, 4 errors |
| Windows host | integration | 1828 passed, 40 skipped |

- The integration run preceded the review fixes, which touch only `tests/evaluation/judge`, `evaluation_deepeval`,
  unit tests and documents.
- The host failures are in `test_worker_health.py`, `test_worker_settings.py` and `test_signal_rules.py`, none
  touched by this change; the same tests pass in the Linux container. Their cause was not investigated.
- `role_bound` and `realmodel` suites were not run.

## Database state

| Run | Before | After |
|---|---|---|
| Host | test tables 0, roles 1, main tables 0 | test tables 0, roles 1, main tables 0 |
| Container | test tables 0, roles 1 | test tables 0, roles 1 |

No restoration was needed. The stand-in export used a third database, `dpe_export_test`. Containers and network
were removed afterwards.
