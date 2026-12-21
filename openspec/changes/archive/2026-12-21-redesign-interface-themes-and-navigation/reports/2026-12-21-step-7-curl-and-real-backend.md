# Task 7.1 and real-backend specs (2026-12-21)

Disposable stack (own network, temporary database, substitute model and embedder, synthetic accounts),
API on 18100, web on 15273. The owner's stack and the demo were not used.

## Requests of the materials screen (curl, reads only, nothing to restore)

```
owner          GET /subjects/{id}/documents -> 200 (expected 200) 3 documents
other teacher  GET /subjects/{id}/documents -> 404 (expected 404) {"code":"NOT_FOUND","message":"Subject not found"}
student        GET /subjects/{id}/documents -> 403 (expected 403) {"code":"FORBIDDEN","message":"You do not have permission to perform this action"}
anonymous      GET /subjects/{id}/documents -> 401 (expected 401) {"code":"UNAUTHORIZED","message":"Invalid or expired token"}
```

## Real-backend Playwright specs (`--workers=1`)

| Run | Result |
|---|---|
| This change, stack model `fake` | 10 passed, 4 failed, 1 skipped |
| Frontend and specs of `main`, same stack | 10 passed, the same 4 failed, 1 skipped |
| This change, API started with CI's `tests.e2e_app` model | 12 passed, 3 failed, 1 skipped (`main-flow` passes) |

## The three pre-existing failures

Each one fails the same way with this change and with the frontend and specs of `main` (f22ada2) on the
same stack (`evidence/real-backend/runs.txt`). The specs expect conditions this disposable stack does not
provide; none of the causes is in the frontend.

| Spec | What is not seen | Condition missing | How the cause is known |
|---|---|---|---|
| `real-backend.spec.ts` "a real 429 states the wait" | the alert "Espere N segundos" | a low login rate limit: the stack sets 1000/minute | the harness settings |
| `student-practice-flow.real-backend.spec.ts` | a link "Practicar con <file>.pdf" | published practice questions: none were seeded | the seed creates none |
| `teacher-aggregates.real-backend.spec.ts` | the table "Preguntas por semana" | activity that reaches the aggregates | inferred: the seed has no conversations, and the aggregates count only ended weeks of approved students (TD-115) |

They stay unverified against a real backend for this change; their screens are covered with mocked data.

`main-flow.real-backend.spec.ts` also failed with the plain substitute model, on both frontends, and
passes with CI's test model.
