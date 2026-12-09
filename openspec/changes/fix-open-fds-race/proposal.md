## Why

On 2026-12-09 the job `backend` of the push to `main` for `b8d573c` (PR #66, a lock-file change) failed in `tests/integration/test_real_server.py::test_temporary_files_do_not_accumulate_over_mixed_uploads` with `FileNotFoundError: '/proc/31577/fd/14'`; the rerun of the same job on the same commit passed, and the four earlier runs of `main` and the PR run were green. The error is not related to the change that was merged (`filelock` is imported by neither `app` nor `tests`).

The cause is a race in the test helper `open_fds_in` (`backend/tests/server_support.py`): it lists `/proc/<pid>/fd` and then reads each link with `os.readlink`. A descriptor that the server closes between the two steps makes `readlink` raise. The helper is called inside `wait_until(...)` by `settled()`, which does not catch it, so a descriptor closing at the wrong moment fails the test instead of being retried. The test sends 20 concurrent uploads, so descriptors are opened and closed all the time, and every test that ends with `settled()` is exposed.

## What Changes

- `open_fds_in` skips a descriptor whose link disappears while it is being read: it is no longer held open, so it is not a leak. Nothing else in the helper changes: files of the directory still held open (also deleted ones) are reported, and a missing process directory still raises.
- A new unit test file, `backend/tests/unit/test_server_support.py`, uses a real child process and its real `/proc/<pid>/fd` to prove that (a) a held file of the directory is reported, (b) a deleted but held file is reported, (c) nothing is reported when nothing is held, (d) a descriptor that vanishes between the listing and the read is skipped while the others are still reported, and (e) a process that is gone is not hidden.

Out of scope: production code, the integration tests themselves, `wait_until`, the timeouts, the CI workflow, the pull requests #62 to #64, GitHub settings, and the other prefix-matching behaviour of the helper (`startswith(str(directory))`).

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `continuous-integration`: adds one requirement (reliable process-inspection helpers in the tests). It does not rewrite any existing requirement, so it does not collide with the paused `ci-reduce-actions-minutes`.

## Impact

- Files: `backend/tests/server_support.py` (one function), new `backend/tests/unit/test_server_support.py`, this change folder. No production code, no `docs/api-spec.yml`, no `docs/data-model.md`.
- Authorization, data isolation, personal data and external services: not affected. The change stays inside the approved MVP scope (quality of the test suite only).
- Cost: none. The change is not security-sensitive, so the independent adversarial review of the standards (section 9.8) is not mandatory; its absence is recorded in `tasks.md`.
