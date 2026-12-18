# Task 4.3 — mutation checks

Date: 2026-12-18. Each mutation is applied to the committed code (`ec605d4`), the named tests are run, and the file is restored to the committed content afterwards (`git status` clean for the backend). Fictitious data; the integration tests ran on a disposable PostgreSQL, the last one on a disposable cluster under the real roles. The script is kept outside the repository (scratchpad of the session); each line below is its output.

A mutation counts only if **a named test fails**; the table lists the tests that failed.

```
### M1 remove the condition in ActivityRepository._scoped
    FAILED tests/unit/test_student_eligibility_condition.py::test_the_activity_scope_requires_an_eligible_student
    FAILED tests/integration/test_student_eligibility_reads.py::test_a_class_padded_with_controlled_accounts_shows_nothing
    2 failed in 3.36s
### M2 remove the condition in SignalRepository._scoped
    FAILED tests/unit/test_student_eligibility_condition.py::test_the_signal_scope_requires_an_eligible_student
    FAILED tests/integration/test_student_eligibility_reads.py::test_the_signal_reads_ignore_students_who_are_not_eligible
    2 failed in 2.60s
### M3 remove the condition in ActivityRepository.enrolled_count
    FAILED tests/unit/test_student_eligibility_condition.py::test_the_enrolled_count_requires_an_eligible_student
    FAILED tests/integration/test_student_eligibility_reads.py::test_the_enrolled_count_ignores_students_who_are_not_eligible
    2 failed in 1.99s
### M4 remove the start at the approval (any approval time counts)
    FAILED tests/unit/test_student_eligibility_condition.py::test_the_activity_scope_requires_an_eligible_student
    FAILED tests/integration/test_student_eligibility_reads.py::test_messages_before_the_approval_do_not_count
    FAILED tests/integration/test_student_eligibility_reads.py::test_approving_a_student_does_not_change_a_week_that_has_ended
    3 failed in 5.56s
### M5 remove the cascade (model and migration)
    FAILED tests/integration/test_user_references.py::test_every_reference_to_users_is_declared_with_its_rule
    FAILED tests/integration/test_user_references.py::test_the_database_enforces_the_declared_rules
    FAILED tests/integration/test_student_eligibility_cli.py::test_deleting_the_account_removes_the_row
    3 failed in 1.25s
### M6 give the application role INSERT on the table
    FAILED tests/unit/test_db_privileges_matrix.py::test_the_eligibility_table_is_written_by_the_operator_role_only
    FAILED tests/unit/test_db_privileges_matrix.py::test_matrix_equals_what_the_code_needs
    2 failed in 0.85s
### M7 let the guard of users accept a change of a student
    FAILED tests/integration/test_db_roles_student_eligibility.py::test_the_command_line_role_still_cannot_change_a_student_account
    1 failed in 1.17s
```

| Mutation (requirement of task 4.3) | Test(s) that fail |
|---|---|
| Remove the condition from `ActivityRepository._scoped` | `test_the_activity_scope_requires_an_eligible_student`, `test_a_class_padded_with_controlled_accounts_shows_nothing` |
| Remove it from `SignalRepository._scoped` | `test_the_signal_scope_requires_an_eligible_student`, `test_the_signal_reads_ignore_students_who_are_not_eligible` |
| Remove it from `ActivityRepository.enrolled_count` | `test_the_enrolled_count_requires_an_eligible_student`, `test_the_enrolled_count_ignores_students_who_are_not_eligible` |
| Remove the start at the approval (any approval time counts) | `test_messages_before_the_approval_do_not_count`, `test_approving_a_student_does_not_change_a_week_that_has_ended` (and the unit check of the statement) |
| Remove the cascade (model and migration) | `test_every_reference_to_users_is_declared_with_its_rule`, `test_the_database_enforces_the_declared_rules`, `test_deleting_the_account_removes_the_row` |
| Give the application role `INSERT` on the table | `test_the_eligibility_table_is_written_by_the_operator_role_only`, `test_matrix_equals_what_the_code_needs` |
| Let the guard of `users` accept a change of a student | `test_the_command_line_role_still_cannot_change_a_student_account` (role-bound) |

All seven mutations were detected and reverted.
