# Tasks 8.1 to 8.6 — corrections after the independent review (finding F-1, F-3, F-4, F-6; F-2 and Q-1 documented)

Date: 2026-12-18. Owner decision: `enrolled_students` must not depend on the eligibility; keep the F8 mitigation; resolve F-3, F-4 and F-6; document F-2 and Q-1 in TD-114. Artifacts were updated first (design D5 revised, D4, risks, spec requirement and three new scenarios, proposal, tasks section 8), then the tests, then the code.

## Red run (task 8.1, before the code)

Command: `pytest tests/unit/test_student_eligibility_condition.py tests/unit/test_activity_inference_vectors.py tests/integration/test_student_eligibility_reads.py tests/integration/test_activity_inference_f8.py`

```
FAILED test_student_eligibility_condition.py::test_the_enrolled_count_does_not_depend_on_the_eligibility
FAILED test_student_eligibility_reads.py::test_a_class_padded_with_controlled_accounts_shows_nothing
FAILED test_student_eligibility_reads.py::test_five_eligible_students_show_the_figures_and_count_only_them
FAILED test_student_eligibility_reads.py::test_the_enrolled_count_counts_students_who_are_not_eligible_too
FAILED test_student_eligibility_reads.py::test_the_approvals_change_nothing_a_teacher_can_see_below_the_minimum_group
FAILED test_student_eligibility_reads.py::test_the_enrolled_count_is_the_same_when_no_whole_week_may_be_shown
FAILED test_student_eligibility_reads.py::test_a_revocation_removes_the_student_from_every_week_and_a_new_approval_restarts
7 failed, 33 passed, 1 xfailed
```

F-3 tests (`test_student_eligibility_commands.py`): collection error before the code (`cannot import name 'MAX_INPUT_CHARS'`). F-4 tests (`test_student_eligibility_concurrency.py`, `test_db_roles_student_eligibility.py`): they passed on the existing code, so no defect was found there; they are kept as regression tests (deviation from "failing first", compensated by the fact that they exercise real concurrent connections and by the role-bound audit invariant).

## What changed

- `ActivityRepository.enrolled_count` no longer references the eligibility table; the now unused helper `is_eligible` was removed (so no one reuses it for a count). The F8 padded-class scenario still shows nothing (`test_f8_is_mitigated_...`, `test_a_class_padded_with_controlled_accounts_shows_nothing`); the residual test and the vector V2 property test pass.
- New inference check (task 8.2): `test_the_approvals_change_nothing_a_teacher_can_see_below_the_minimum_group` requires the whole response, not only the enrolled count, to be identical while fewer than five eligible students are active, whatever is approved or revoked; `test_the_enrolled_count_is_the_same_when_no_whole_week_may_be_shown` covers the response with no whole week. The enrolled count enters no rate, no denominator and no threshold (`activity_service.py`: it is only copied into the response). Residual left in TD-114 (10): whether `active_students` is shown depends on five eligible active students.
- F-3: lines are numbered by the line feed only; control, format, NUL, line and paragraph separator characters make the line refused (also at the edges, where the old `strip()` removed them); two spellings count once; the standard input is read up to `MAX_INPUT_CHARS` and a longer input is refused without reading the rest.
- F-4: concurrent approvals of the same students (8 commands), approval against revocation (15 rounds), approval against the deletion of the account (15 rounds), a refused batch next to a valid one, and, under the real roles, two operators racing on one student with the audit invariant (additions minus removals equal the remaining rows; no email).
- F-6: task 5.5 ticked (the docs were updated in the first commit). F-2, Q-1 and the F-1 cost: TD-114 items 8 to 10.

## Mutation checks (task 8.2 and 8.3; each reverted from the saved bytes)

```
== M8 enrolled count depends on eligibility again
   FAILED tests/unit/test_student_eligibility_condition.py::test_the_enrolled_count_does_not_depend_on_the_eligibility
   FAILED tests/integration/test_student_eligibility_reads.py::test_a_class_padded_with_controlled_accounts_shows_nothing
   FAILED tests/integration/test_student_eligibility_reads.py::test_five_eligible_students_show_the_figures_and_count_only_them
   FAILED tests/integration/test_student_eligibility_reads.py::test_the_enrolled_count_counts_students_who_are_not_eligible_too
   FAILED tests/integration/test_student_eligibility_reads.py::test_the_approvals_change_nothing_a_teacher_can_see_below_the_minimum_group
   FAILED tests/integration/test_student_eligibility_reads.py::test_the_enrolled_count_is_the_same_when_no_whole_week_may_be_shown
   FAILED tests/integration/test_student_eligibility_reads.py::test_a_revocation_removes_the_student_from_every_week_and_a_new_approval_restarts
   FAILED tests/integration/test_activity_inference_f8.py::test_f8_is_mitigated_a_teacher_cannot_recover_one_real_students_questions
   8 failed, 22 passed in 41.48s
== M9 lines split on any separator again
   FAILED tests/unit/test_student_eligibility_commands.py::test_a_line_with_a_control_or_unusual_separator_is_one_refused_line[\x0c]
   FAILED tests/unit/test_student_eligibility_commands.py::test_a_line_with_a_control_or_unusual_separator_is_one_refused_line[\x85]
   FAILED tests/unit/test_student_eligibility_commands.py::test_a_line_with_a_control_or_unusual_separator_is_one_refused_line[\u2028]
   FAILED tests/unit/test_student_eligibility_commands.py::test_a_line_with_a_control_or_unusual_separator_is_one_refused_line[\u2029]
   FAILED tests/unit/test_student_eligibility_commands.py::test_a_line_with_a_control_or_unusual_separator_is_one_refused_line[\x0b]
   FAILED tests/unit/test_student_eligibility_commands.py::test_a_line_with_a_control_or_unusual_separator_is_one_refused_line[\x1c]
   FAILED tests/unit/test_student_eligibility_commands.py::test_a_separator_at_the_edge_of_a_line_is_not_trimmed_away
   7 failed, 20 passed in 0.55s
== M10 no check of forbidden characters
   FAILED tests/unit/test_student_eligibility_commands.py::test_a_separator_at_the_edge_of_a_line_is_not_trimmed_away
   1 failed, 26 passed in 0.47s
== M11 unbounded read of the input
   FAILED tests/unit/test_student_eligibility_commands.py::test_the_input_is_read_up_to_a_limit_and_a_larger_one_is_refused
   1 failed, 26 passed in 0.51s
== M12 input beyond the limit is not refused
   FAILED tests/unit/test_student_eligibility_commands.py::test_the_input_is_read_up_to_a_limit_and_a_larger_one_is_refused
   1 failed, 26 passed in 0.49s
```

M10 is caught by the edge-of-line test only, because the e-mail validator already refuses control characters inside an address; the explicit check is defence in depth and is kept.

## Gates after the last change

| Check | Result |
|---|---|
| `ruff check --no-cache`, `ruff format --check` (backend) | clean, 509 files |
| Unit suite | 2884 passed; failures only the local-environment ones of step 5.2 (3 worker tests; 4 errors from huge parametrize ids). Two further failures of the privilege inventory appeared after a `Protocol` class with a method named `read` was added (the analyser treats a project-defined name as an application call); fixed by using `TextIO`, both pass |
| Integration suite (not role-bound) | 1825 passed, 40 skipped |
| Role-bound suite, disposable cluster | 558 passed, 4 failed: the Windows API-process tests (`_overlapped`, WinError 10106), as in step 5.2 |
| Targeted re-run on the final code (CLI, concurrency, reads, F8; role-bound eligibility, least privilege, audit) | 85 and 66 passed |
| `openspec validate --all --strict` | 50 passed |
| `mypy --strict`, `alembic check` | blocked on this host (Application Control); run by the CI of the pull request |

## Addendum to the manual run of step 5.3

The transcript of `2026-12-18-step-5-3-manual-run.md` was taken with the first version of D5 (eligible-only enrolled count): it shows `enrolled: 0, 1, 5, 1`. With D5 revised the same run gives the number of enrolled accounts (5) in every step; the figures, the refusals and the audit are unchanged. The scenario is covered again by the integration tests above; the manual run was not repeated because only that one field changes.

## Second review and its corrections (task 8.7)

The second independent review (`2026-12-18-step-8-6-second-adversarial-review.md`) gave PASS WITH GAPS, no Blocker or Major, F-1 closed. Its minor findings were fixed in a further commit, tests first:

- N-1 (an approval racing the deletion of the account failed with a foreign-key error and a traceback): red run of the new deterministic two-session test (`ForeignKeyViolation`), then the repository locks the accounts (`ORDER BY id`, `FOR KEY SHARE`) before inserting; the test passes and the real CLI role runs the commands (`test_db_roles_student_eligibility.py`, `test_least_privilege_coverage.py`: 74 passed). Cost recorded in TD-114 (11): the lock needs the `UPDATE` privilege that the CLI role holds on `users`.
- N-2: input that is not UTF-8 is refused; a lone carriage return ends a line on a real standard input (spec says so); `--email` is normalised like a batch line (`normalise_single`). Red run: collection error (`normalise_single` missing).
- N-3: the racing tests are labelled as smoke tests. N-4: wording fixed in proposal, ticked tasks, development guide and spec. Q-1: sequence written in TD-114 for the owner to accept.
- TD-071 now reads "mitigated for the demonstrated vector, with residuals (TD-114)"; it stays open, never closed or accepted.

Final gates after the last change: `ruff check --no-cache` and `ruff format --check` clean; unit 2889 passed (the same 3 failures and 4 errors of this host as before); integration 1826 passed, 40 skipped and 1 error, a Windows teardown of the temporary `server.log` of `test_student_learning_progress_real_server.py` (WinError 32) that passed in the previous run and does not touch this change; role-bound 558 passed and the same 4 Windows API-process failures; `openspec validate --all --strict` 50 passed. `mypy --strict` and `alembic check` are left to the CI.
