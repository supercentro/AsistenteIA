# student-learning-progress: implementation and verification report (2026-12-15)

Disposable Docker containers only (database, Python, Playwright image); nothing of the owner's stack, ports or
persistent database was touched; no model call; fictitious data.

## TDD evidence (red before green)

- Backend: `reports/2026-12-15-red-backend.txt`: the unit file failed at collection (module missing); the
  integration file had 29 failed and 7 passed (the 7 are denied cases that answer 404/401/403 anyway).
- Frontend: `reports/2026-12-15-red-frontend.txt`: 16 failed, 8 passed before the pages existed.

## Results after the last change

| Gate | Result |
|---|---|
| `ruff check --no-cache`, `ruff format --check` | clean (492 files) |
| `mypy --strict app tests` | no issues (453 files) |
| Unit | 2950 passed, 11 skipped, 2 xfailed (full run); 2988 passed after the last additions |
| Integration (not role bound) | 1785 passed |
| Privilege gate, 7 stages | all exit 0: privilege-unit 156 passed, role-suites 552 passed, roles-mode 713 passed |
| New real-server file (Uvicorn, production arguments) | 2 passed |
| Frontend: Prettier, ESLint, `tsc -b`, build | clean |
| Frontend Vitest | 1073 passed, 1 failed in the coverage run (`StudentPracticePage` consent redirect, 1.2 s against a 1 s `vi.waitFor`; file untouched by this change); alone it passes 3 of 3; new file 25 passed |
| Playwright (mocked, includes the new 320 px spec with axe) | 57 passed, 11 skipped (real-backend specs) |
| `alembic check` | not needed: no model or migration change (D1) |

## Mutation checks (removed the guarded code in a copy, one at a time)

| Removed | Test that failed |
|---|---|
| student filter of the evolution answers | `test_another_student_never_enters_the_figures` |
| student filter of the coverage | `test_another_students_answers_do_not_cover_my_questions` |
| enrolment check of the evolution | `test_without_enrolment_nothing_is_read_and_it_returns_with_enrolment` |
| revision rule of the coverage | `test_coverage_counts_published_questions_answered_at_their_current_revision` |
| minimum of 3 attempts | `test_no_change_is_stated_with_fewer_than_three_attempts[1]` |

The unmutated baseline passed (51 tests).

## Worst case of D9 (`reports/2026-12-15-worst-case-measurement.py`)

One student, 20 subjects x 10 documents x 100 questions x 50 attempts of 100 answers. The script prints the
seed counts: 10 000 attempts, 1 000 000 answers, 20 000 questions (premise proven before timing).

| Reading | Before | After |
|---|---|---|
| Evolution of one document | 2062 ms median | **19 ms** |
| Overview page of 20 subjects | 570 ms | 584 ms |
| Overview page of 1 subject | 53 ms | 64 ms |

The first measurement found that the coverage searched all the student's answers by question (no index) once
per question; restricting it to the attempts of the document fixed it (lesson L77).

## Adversarial review (independent subagent, static)

Verdict **PASS WITH GAPS**: no blocker, no major. Fixed: api-spec 422 of the overview; test that nothing stays
in the query cache or the browser storage; two dead strings removed. Recorded in TD-110: no `no-store` header
in the API (8), the different message of a malformed id (9). Left as stated: the log test proves "no logger
call exists" (the service does not log); the statement-count test uses one question repeated.
Questions for the owner: (7) approval of the `2026-12-v2` wording (task 1.3); (8) the filename of a document of
the student's own subject is readable by its id (the same as the existing practice routes); (9) the cumulative
figure ignores revisions while coverage does not, accepted in the spec and TD-110(3).

## Not done

- Task 1.3 / 3.3: the owner reviews and approves the wording of the policy `2026-12-v2` (draft in
  `strings.es.ts`, section "purpose"); it is not a legal opinion (TD-064, R-D10 open).
- Task 7.1: a browser run against the real backend. Covered instead by the mocked 320 px Playwright spec and the
  real-server HTTP test; no browser was run against a real backend.
