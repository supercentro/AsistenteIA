# TDD and mutation evidence (tasks 2.1, 3.1, 4.1 to 4.3)

Commands run inside the throw-away test image, from `backend/`.

## Failing runs before the implementation

- `pytest -q tests/unit/test_judge_*.py` → 6 collection errors, `ModuleNotFoundError: No module named 'tests.evaluation.judge'`.
- `pytest -q tests/unit/test_evaluation_performance.py tests/integration/test_evaluation_performance.py` → collection error, `No module named 'tests.evaluation.performance'`.

Deviation: these are collection failures (missing module), not assertion failures. The command line
(`judge/__main__.py`) was written without a test first; it is exercised by the runs of task 7.3.
Compensation: the mutations below.

## Mutations (on a temporary copy of the tree)

| Mutant | Failing tests |
|---|---|
| Cap not enforced | `test_the_request_over_the_cap_is_not_admitted`, `test_reaching_the_cap_leaves_the_rest_not_scored_with_the_reason` |
| Unusable result scored as zero | `test_a_result_outside_zero_and_one_is_unusable` |
| Failure scored as zero | `test_a_failure_is_never_zero_and_only_its_kind_is_kept`, `test_reaching_the_cap_leaves_the_rest_not_scored_with_the_reason` |

## After

351 passed (evaluation and source-review tests, unit and integration; 294 existed before the change).
`mypy --strict app tests`: no issues. `ruff check`: clean.

## Owner approval, material note and review 5 (2026-12-22)
Run in the test container, `--network none`.
- Before the code of `material_note` and the approvals: `pytest tests/unit/test_judge_*.py`, 4 failed, 185
  passed (unknown field, missing loader method, pending references, no report note).
- Before the fixes of review 5: `pytest tests/unit/test_judge_comparison.py tests/unit/test_judge_score_command.py`,
  2 failed, 20 passed (`endpoint` compared as compatible, no label in the full report).
- Deviation: the test of a missing or unreadable references file (task 1.2) was added after the loader and
  passed at once. Mutation: without `OSError` in the loader's `except`, 1 failed; restored.

## CI of PR #159: golden set digest and line endings (2026-12-23)
- Red, in CI and on a local clone with `core.autocrlf=false`: `pytest tests/unit/test_judge_preflight.py
  tests/unit/test_judge_references.py`, 2 failed, 25 passed (digest `88c122a4...` against the approved `568aef76...`).
- Cause: the digest is taken over the bytes of the checkout; the approved value is that of a CRLF working copy.
- Fix: `.gitattributes` sets `eol=crlf` for `backend/tests/evaluation/golden_set*/**`. No content, code or
  recorded digest changes. Pinning v0.2 alone made one other test fail (v0.3 must hold the same corpus bytes).
- Green on the same clone, whole unit suite: 3205 passed, 11 skipped, 23 deselected, 1 xfailed.
