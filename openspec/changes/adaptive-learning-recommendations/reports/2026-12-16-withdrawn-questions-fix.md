# Fix of the open Major: only published questions count for `reinforce` and `look` (2026-12-16)

Option A, approved by the owner. Finding F1 and F2 of `2026-12-16-focused-review-and-disposable-cases.md`. No stored answer is changed or deleted. Run on disposable containers (PostgreSQL 15 with pgvector, Python 3.12), removed afterwards.

## Failing run before the change

Backend (`tests/integration/test_practice_recommendations_api.py`):

```
FAILED tests/integration/test_practice_recommendations_api.py::test_a_withdrawn_topic_beside_a_published_one_is_not_recommended[draft]
FAILED tests/integration/test_practice_recommendations_api.py::test_a_withdrawn_topic_beside_a_published_one_is_not_recommended[deleted]
FAILED tests/integration/test_practice_recommendations_api.py::test_a_topic_withdrawn_in_part_counts_only_its_published_questions
3 failed, 32 passed, 34 warnings in 19.20s
```

The two other new tests (published again; stored answers and history unchanged) passed before the change: they guard behaviour that must not change.

Interface:

```
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  src/pages/PracticeRecommendations.test.tsx > what to practise next > says in the rules of reinforce and look that only published questions count
AssertionError: expected 'Regla: al menos 3 preguntas distintas…' to contain 'publicadas'
      Tests  1 failed | 11 passed (12)
```

## Mutation check of the condition

```
== MUTATION: published-state condition removed from latest_answers
FAILED tests/integration/test_practice_recommendations_api.py::test_a_withdrawn_topic_beside_a_published_one_is_not_recommended[draft]
FAILED tests/integration/test_practice_recommendations_api.py::test_a_topic_withdrawn_in_part_counts_only_its_published_questions
2 failed, 52 passed, 34 warnings in 18.11s
== restored
54 passed, 34 warnings in 17.76s
```

The deleted-question case stays green under this mutation because the join itself drops a deleted question.

## After the change (backend, commands of CI)

- `ruff check`, `ruff format --check`, `mypy --strict app tests`: clean.
- Unit: 2980 passed, 23 deselected, 2 xfailed. Integration (`-m "not role_bound and not realmodel"`): 1825 passed, 553 deselected.

## Not run locally

- Interface gates (types, lint, format, Vitest, build, Playwright): the command was stopped because the machine ran low on memory, before writing any result. The CI of the pull request is the record.
- Role-bound privilege suites: CI (`privileges`). The new join reads `practice_questions`, which the API role could already read; CI is the proof.
- **Worst-case measurement of D12 with the new join: not repeated.** The figures of `2026-12-16-worst-case-measurement.txt` are for the previous query.
- The reproduction against a real server (`2026-12-16-disposable-cases.sh`) was not repeated; its output file is the run before the fix.

## CI of the pull request, at `6ab4dc3`

All checks pass: `backend`, `frontend` (types, API types, lint, format, unit and component tests, build, Playwright), `privileges` and CodeQL. The first run, at `fbf163b`, failed `frontend` (findings M1 and M2 of the review).
