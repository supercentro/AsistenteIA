# Retry, resume and citation markers (tasks 4.4 to 4.6)

Date: 2026-12-22. Approved by the owner after the spike run. **No Gemini request**: tests with a fake
judge and the real library against the stand-in API, containers without network.

## Failing runs first
- The judge tests before the implementation: 23 failed, 120 passed.
- `tests/unit/test_judge_resume.py`: collection error, `tests.evaluation.judge.resume` did not exist.

## After
- Judge tests: 155 passed. Unit suite: 3167 passed, 11 skipped, 23 deselected, 1 xfailed.
- `ruff check --no-cache`, `ruff format --check`: clean. `mypy --strict app tests`: no issues (504 files).
  The adapter is outside that scope, as before (TD-118 (2)).
- `verify_offline.py`, all checks passed: a passing `503` gives 3 scores in 8 requests; a permanent one
  and a timeout stop after 6 requests (3 calls); only the first faithfulness request carries `[1]`;
  no other host.
- Spike through `score.py` against the stand-in: stopped at 46 requests; resume with another revision
  refused; resume asked for the 110 missing ones and reused 17 scores. Its gate values come from fixed
  stand-in answers and say nothing about the judge.

## Mutations (each on a copy, each caught)
| Mutation | Failing tests |
|---|---|
| retry not counted | 9 |
| retry ignores the cap | 1 |
| every error status retried | 4 |
| resume ignores differences | 7 |
| markers removed for every metric | 2 |
| provider losses never excuse a gate | 1 |

## Added beyond the request
A gate that a finished trial misses only because of transient provider failures is reported as not
measured. Before, the stop at two failures made every such run "not measured"; with a more tolerant
stop, G4 would have been reported failed for a `503`.

## Not done
- The integration suite was not rerun (no changed module is used by it beyond the unit coverage).
- No independent review of these changes yet (task 7.8 and a focused review before another real run).
- Ceilings stay at 165 and 250. With about 20% of requests failing, a spike needs about 185, so it
  would likely need a resume with a new authorisation.
