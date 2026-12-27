# Group 10: independent adversarial review (2026-12-27)

A separate agent with a clean context reviewed the uncommitted work, read only, with no provider call. Verdict: **PASS WITH GAPS**, no blocker or major, seven minor. It found no path past the cap, no key in files or command lines, and no behaviour change of the pipeline, the scorers or the first diagnostic.

| # | Finding | Fix |
|---|---------|-----|
| 1 | `*.log` in `.gitignore` would leave three evidence logs out of the commit | Exception for `reports/diagnostic-1/*.log` |
| 2 | A comparison without every attempt could read `meets` | The reading requires each attempt once, and the key to name each |
| 3 | Malformed marks or keys not refused, `"wrong": ""` read as nothing wrong | Shape of each mark checked; the sheet is checked against the key |
| 4 | `ComparisonGate` never had an effect | Removed; the stop belongs to the scorer |
| 5 | No guard of which format each arm sends; settings of the schema arm not recorded | `verify_formats.py` runs the command; `metric_settings` per arm; mutation check |
| 6 | Design 23 said the citation markers were removed; faithfulness receives them | Text corrected and a marking rule added (a marker is not a claim) |
| 7 | The sheet did not carry the answer it is checked against | It does |

Tests of findings 2, 3 and 7 failed before the fixes (`group10-red.txt`). The fixes were checked by the implementing session (tests, mutation, rehearsal) and not reviewed again.

Accepted: blindness while marking rests on procedure (TD-122 (14)). Marks made for another shuffle of the same run are caught only when an id or position does not fit.

## Gates on the finished tree

`ruff check --no-cache` and `ruff format --check` clean; `mypy --strict app tests` clean (553 files, container); unit 3638 passed, 124 skipped, 3 failed and 4 errors, the known limits of this host; `openspec validate --strict` valid. Integration tests not run here: none imports a changed module; CI runs them on the Pull Request.
