# Step N+2 Report - curl checks of the quality operations

- Date: 2026-12-25
- Change: rag-regression-detection
- Agent: Claude Code (claude-sonnet-5-6)

## Setup

Disposable API `kan8-api` (image `asistenteia-backend:latest`, worktree `backend/app` mounted read only) on
`127.0.0.1:18061`, database `asistenteia` of the throwaway container `kan8-db`, `LLM_BACKEND=fake`,
`EMBEDDER_BACKEND=fake`, `AI_QUALITY_DASHBOARD_ENABLED=true`. Accounts created for this check: administrator
with second factor, teacher, student. No provider call. The owner's stack and database were not used.

The checks are three reads, so they change no data. Run again after the fixes of the adversarial review.

## Transcript (status and error code; no tokens)

```
GET /runs as admin -> 200, unreadable_count=0
  b2b79dac2a9efc7b deepeval: status=reference calibrated=False
  50d6ba84c3db1842 ragas: status=reference calibrated=False
GET /runs/b2b79dac2a9efc7b -> 200, cases=32, assessment=reference
GET /comparison?baseline&run -> 200, incompatible=['engine', 'engine_version', 'metric_settings']
GET /admin/rag-quality/runs as anonymous -> 401 UNAUTHORIZED
GET /admin/rag-quality/runs/b2b79dac2a9efc7b as anonymous -> 401 UNAUTHORIZED
GET /admin/rag-quality/comparison as anonymous -> 401 UNAUTHORIZED
GET /admin/rag-quality/runs as bad token -> 401 UNAUTHORIZED
GET /admin/rag-quality/runs/b2b79dac2a9efc7b as bad token -> 401 UNAUTHORIZED
GET /admin/rag-quality/comparison as bad token -> 401 UNAUTHORIZED
GET /admin/rag-quality/runs as student -> 403 FORBIDDEN
GET /admin/rag-quality/runs/b2b79dac2a9efc7b as student -> 403 FORBIDDEN
GET /admin/rag-quality/comparison as student -> 403 FORBIDDEN
GET /admin/rag-quality/runs as teacher -> 403 FORBIDDEN
GET /admin/rag-quality/runs/b2b79dac2a9efc7b as teacher -> 403 FORBIDDEN
GET /admin/rag-quality/comparison as teacher -> 403 FORBIDDEN
GET /admin/rag-quality/runs/0000000000000000 as admin -> 404 NOT_FOUND (expected 404)
GET /admin/rag-quality/runs/not-an-id as admin -> 422 VALIDATION_ERROR (expected 422)
GET /admin/rag-quality/runs/%00%01 as admin -> 422 VALIDATION_ERROR (expected 422)
GET /admin/rag-quality/runs/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa as admin -> 422 VALIDATION_ERROR (expected 422)
GET /admin/rag-quality/comparison?baseline=0000000000000000&run=50d6ba84c3db1842 as admin -> 404 NOT_FOUND (expected 404)
GET /admin/rag-quality/comparison as admin -> 422 VALIDATION_ERROR (expected 422)
GET /admin/rag-quality/comparison?baseline=%2e%2e&run=50d6ba84c3db1842 as admin -> 422 VALIDATION_ERROR (expected 422)
POST /runs as admin -> 405
```

`422` for identifiers that are malformed, oversized or contain control characters; `405` for a write method.

## Outcome

PASS. Disposable API removed afterwards.
