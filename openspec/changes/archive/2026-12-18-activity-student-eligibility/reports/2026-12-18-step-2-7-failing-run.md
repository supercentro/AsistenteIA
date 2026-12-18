# Step 2.7 — failing run before the implementation

Date: 2026-12-18. Branch `feature/activity-student-eligibility` at `5b33510` plus the new tests only (no implementation). Disposable PostgreSQL 15 + pgvector 0.8.7 container on a private port; `APP_ENV=test`; no Gemini call.

Command (from `backend/`):

```
uv run pytest tests/unit/test_student_eligibility_condition.py tests/unit/test_student_eligibility_commands.py tests/unit/test_db_privileges_matrix.py tests/integration/test_student_eligibility_cli.py tests/integration/test_student_eligibility_reads.py tests/integration/test_user_references.py -q -p no:cacheprovider --continue-on-collection-errors
```

Result: **35 failed, 26 passed, 1 error in 20.49s** (35 failures plus one collection error: `app.services.student_eligibility_service` does not exist yet).

Failing tests by file:

- `tests/integration/test_student_eligibility_cli.py`: 15
- `tests/integration/test_student_eligibility_reads.py`: 12
- `tests/integration/test_user_references.py`: 2
- `tests/unit/test_db_privileges_matrix.py`: 2
- `tests/unit/test_student_eligibility_commands.py`: 1
- `tests/unit/test_student_eligibility_condition.py`: 4

The 26 tests that pass already guard what must not change (for example the student-owned read does not use the eligibility, the parser rejects both forms, the refusals of another teacher, a student and an anonymous caller).

Cause of the failures: the table, the repository condition, the service, the two commands and the privilege entries do not exist yet.
