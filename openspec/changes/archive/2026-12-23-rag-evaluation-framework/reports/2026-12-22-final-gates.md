# Final gates before the baseline (task 7.8)

Run on 2026-12-22 after the last code and test change. Throw-away containers, branch mounted read-only.

| Gate | Result |
|---|---|
| `ruff check --no-cache`, `ruff format --check` | clean, 547 files |
| `mypy --strict app tests` (container) | no issues in 505 files |
| Unit suite | 3205 passed, 11 skipped (git not in the container), 23 deselected, 1 xfailed (TD-069) |
| The git-dependent files, on the host | 81 passed |
| Integration, `-m "not role_bound and not realmodel"` | 1868 passed, 564 deselected; only a unit test file and documents changed afterwards |
| Database state around the integration run | 0 public tables in `asistenteia_test` before and after, same databases |
| `verify_offline.py`, stand-in rehearsal of the baseline | passed; 160 requests |
| `openspec validate` (change and specs, strict) | valid; 53 of 53 |
| Key patterns in modified and untracked files | none found |
| `backend/app`, `frontend`, compose, workflows, product lock | unchanged |

Not run: the role-bound suite and privilege gate (no schema, grant or repository change). `pip-audit` was not
repeated: the isolated lock did not change. Judge requests made in this pass: 0.

These gates are run again after the baseline adds its reports (tasks 6.3 and 6.5).

## After the baseline (same day)
Only reports, task marks and the debt register changed. Run again: ruff and format clean, `mypy --strict` clean
(505 files), unit suite 3205 passed, `openspec validate` of the change and of 53 specs valid, no key pattern.
