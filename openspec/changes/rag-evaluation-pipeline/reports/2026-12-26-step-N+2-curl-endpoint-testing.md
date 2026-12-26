# Step N+2 Report - curl checks

- Date: 2026-12-26
- Change: rag-evaluation-pipeline
- Agent: Claude Code (claude-sonnet-5-6)

Disposable API (`asistenteia-backend:latest`, worktree `backend/app` mounted read only) on `127.0.0.1:18071`
with a restricted database role, fake model and embedder, `AI_QUALITY_DASHBOARD_ENABLED=true`. Administrator
with second factor, teacher and student created for the check. The operations are reads.

| request | admin | anonymous | student | teacher |
|---|---|---|---|---|
| GET /runs | 200, both `reference`, `absent_reasons=[]` | 401 | 403 | 403 |
| GET /runs/{id} | 200, `absent_reasons=[]` | 401 | 403 | 403 |
| GET /comparison | 200 | 401 | 403 | 403 |

As administrator: unknown identifier 404, control characters 422, `POST /runs` 405. No 500 or traceback in the
log. No token was recorded; API, database and network removed afterwards.
