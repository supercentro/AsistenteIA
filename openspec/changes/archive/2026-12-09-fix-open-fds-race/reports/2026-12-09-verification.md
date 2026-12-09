# Verification report - fix-open-fds-race

- Date: 2026-12-09
- Base: `origin/main` b8d573c, worktree `../AsistenteIA-fds-wt`, branch `feature/fix-open-fds-race` (uncommitted)
- Environment: throwaway container `asistente-f3-tests:local`, `--network none`, repository mounted read-only, copy in `/tmp/work`. No database involved (state not applicable).

## Evidence of the failure being fixed
Run 48310404488 (push to `main`, b8d573c), job `backend`, attempt 1: `FAILED tests/integration/test_real_server.py::test_temporary_files_do_not_accumulate_over_mixed_uploads - FileNotFoundError: [Errno 2] No such file or directory: '/proc/31577/fd/14'` (1 failed, 1359 passed). Attempt 2 of the same job on the same commit: success. Earlier runs of `main` and the PR run: success.

## Failing-first run (task 1.2)
`pytest tests/unit/test_server_support.py` with the helper of `origin/main`:
`1 failed, 4 passed` - only `test_a_descriptor_closed_between_the_listing_and_the_read_is_skipped` fails (`FileNotFoundError: '/proc/14/fd/3'`). The four scenarios that prove real held files are reported, and a missing process is not hidden, pass with the old and the new helper: the fix does not weaken them.

## With the fix
- Targeted file, 30 consecutive runs: 30 x `5 passed`.
- `ruff check --no-cache .`: all checks passed. `ruff format --check .`: 397 files already formatted.
- `mypy --strict app tests`: no issues in 377 source files.
- `pytest tests/unit`: 2438 passed, 11 skipped, 23 deselected, 2 xfailed (2433 + the 5 new tests; the skips and xfails are the existing ones).
- `openspec validate --all --strict`: 39 passed, 0 failed.

## Not run here
`tests/integration/test_real_server.py` needs PostgreSQL; it runs in the `backend` job of the pull request. The race itself is not reproduced against a live server; it is reproduced deterministically by the new unit test.

## Remote evidence (added at closure)
- Pull request #68, head b09702c: `backend`, `frontend`, `privileges`, CodeQL and both `analyze` jobs passed on the `pull_request` and the `push` runs. In both `backend` runs `tests/unit/test_server_support.py` passed (5 tests, 2449 unit tests) and `tests/integration/test_real_server.py` passed (13 tests; integration suite 1360 passed, 543 s and 485 s).
- Merged as 964365c. The CI of `main` on 964365c: `backend`, `frontend`, `privileges` and both `analyze` jobs passed. Protections after the merge: `protect-main` active, no bypass, required checks `backend`, `frontend`, `privileges`.
- Limit: one green run per event does not prove the intermittency is gone (the failure had appeared once in six runs of `main`). The deterministic unit test of the race is the evidence of the fix; the next runs of `main` keep being watched.
