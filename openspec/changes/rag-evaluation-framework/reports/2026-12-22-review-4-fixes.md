# Fixes of review 4 (tasks 4.7 and 4.8)

Date: 2026-12-22. No Gemini request and no `.env` read; ledger unchanged (`spent` 20 of 165).

## Changes
| Finding | Fix |
|---|---|
| 1 Stand-in run resumable as real | The fingerprint records the kind of endpoint |
| 2 "Not measured" hid a failed gate | G5: a lost pair counts at best as a gap of 0; G6: a lost original at best 1, a lost control 0 |
| 3 Resume repeated unusable results | Each trace entry has an outcome; `scored` and `unusable` are final, `lost` and `not_sent` are asked again |
| 4 Revision defaulted to `unknown` | A real run is refused without `--revision` |
| 6 Losses counted as unusable | Only unusable results count towards the four |
| 7 Marker punctuation | Not changed; recorded in TD-118 (13) |
| 8 Half-written trace, leftover directory | Trace and `run.json` replaced whole; a refused authorisation removes its directory |
| 9 No test of `score.py` | `tests/unit/test_judge_score_command.py` with a fake adapter; docs updated |
| 5 Stale GO/NO-GO | Superseded by `2026-12-22-spike-go-no-go-2.md` |

Added limit, found while fixing 3: TD-118 (14), resuming an older run of a chain.

## Test first
Before the code: 15 tests failed and 146 passed; `test_judge_resume.py` did not import (`endpoint_of` missing).
After: judge tests 176 passed.

## Mutation checks
Each removes one guard in a throw-away copy; every one makes a test fail: endpoint out of the fingerprint (3),
revision not required (2), unusable asked again (2), G5 ignoring the gaps (1), G6 excusing any lost original
(2) or control (1), losses counted as unusable (1), cap cut read as unusable (1), trace written in place (1),
directory left after a refusal (1).

## Gates
- Unit suite: 3188 passed, 11 skipped, 23 deselected, 1 xfailed.
- `ruff check --no-cache` and `ruff format --check`: clean (547 files).
- `mypy --strict app tests`: no issues in 505 files. The adapter `backend/evaluation/` is outside (TD-118 (2)).
- `openspec validate rag-evaluation-framework --strict` and `--specs --strict` (53/53): pass.
- Integration suite not rerun: no integration test imports the judge modules.

## Against the stand-in, no network
- `verify_offline.py`: all checks passed.
- `score.py` with the RAGAS adapter: a run with one unusable metric was stopped by 503 at 46 requests
  (2 unusable, 15 scored, 3 lost; gates not measured). Resuming it in real mode, a real run without revision
  and one without the flag were refused with no request and no directory. The stand-in resume asked 110,
  carried 15 scores and 2 unusable results; a resume of that one asked 0.

## Confirmation review (task 4.9)

Independent subagent, no network, no `.env`, worktree mounted read-only. The implementing session compared the
digests of the 79 changed files before and after that review: unchanged.
**PASS WITH GAPS**: findings 1, 2 and 3 closed; no new blocker or major. It ran the judge tests (176 passed),
`verify_offline.py` and its own experiments (6000 randomised gate trials, the real adapter against a stand-in,
a killed process).

| New minor | Outcome |
|---|---|
| N1 G5 read failed with 9 pairs although the lost one could pass it | Fixed: one best-case rule for any number of pairs; test failed first (1 failed, 22 passed) |
| N2 A non-transient rejection is stored as unusable and is final | Not changed; TD-118 (15) |
| N3 A stand-in report does not say so | Not changed; TD-118 (16) |

The N1 fix came after the first pass. The same reviewer then confirmed it: **PASS**, only G5 changed in
`spike.py`, its 6000-trial fuzz reports 0 violations (42 before), judge tests 178 passed.

## Gates after the last code change (N1)
- Unit suite: 3190 passed, 11 skipped, 23 deselected, 1 xfailed.
- `ruff check --no-cache`, `ruff format --check`: clean. `mypy --strict app tests`: no issues in 505 files.
- `openspec validate` of the change and of the specs (53/53): pass.
- The 10 mutations of above, repeated: each still makes a test fail.
- `verify_offline.py` and the stand-in resume scenario: same results as above.

The figures of the "Gates" section above are those before N1.
