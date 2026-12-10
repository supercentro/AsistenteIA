# Mutation checks (task 2.4), 2026-12-10

Each mutation was applied to `backend/app`, `test_rag_service_context.py` and `test_retrieval_context.py` were run in `asistente-f3-tests:local` (no network), and the file was restored byte for byte afterwards.

| mutation | file | result |
|---|---|---|
| read the history of another conversation (the student id replaced by a random one) | `rag_service.py` | killed: 1 failed, 4 passed |
| put the context before the question | `retrieval_context.py` | killed: 1 failed, 1 passed |
| skip the enrolment check | `rag_service.py` | killed: 1 failed, 8 passed |
| log the contextual text | `rag_service.py` | killed: 1 failed, 19 passed |

Also: removing the refusal of a second run in `exclusive_database` makes `test_a_second_run_on_the_same_database_is_refused` fail.
