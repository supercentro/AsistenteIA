# Final gates (task 11.1), re-run before publishing

| Gate | Result |
|---|---|
| `ruff check --no-cache` / `ruff format --check` | clean, 561 files |
| `mypy --strict app tests` (Linux container) | no issues, 516 files |
| Unit tests (Linux container) | 3273 passed, 11 skipped, 23 deselected, 1 xfailed |
| Integration tests (Linux container, `-m "not role_bound and not realmodel"`) | 1868 passed, 564 deselected |
| Database state (disposable) | tables 0 and roles 1, before and after |
| `verify_offline.py`, `--network none` | all checks passed, only 127.0.0.1 |
| `openspec validate --strict` | valid |
| Secret pattern scan of added lines and new files | no match |
| `backend/uv.lock`, `backend/evaluation/uv.lock`, `frontend/`, `backend/app` | unchanged |

Not covered: `evaluation_deepeval/` is outside `mypy` and CI (TD-119); `role_bound` and `realmodel` suites not run
here. The changes made after the second review pass (minor fixes, controls, label origin) were not reviewed again.
