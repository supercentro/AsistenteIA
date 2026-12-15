# Step 7: manual endpoint testing with curl

2026-12-15. Disposable containers (PostgreSQL 15 with pgvector, Uvicorn started as in production with `app_factory --factory --no-proxy-headers`, fake model and embedder, a non-superuser database role). Fictitious data; the containers are removed afterwards. No persistent environment and no provider was used.

27 requests, all with the expected status:

| Group | Checked |
|---|---|
| Authentication, role, consent | `401` without token, `403` teacher, `403 CONSENT_REQUIRED` before accepting `2026-12-v1` |
| Saving | `201`; `200` for the same key; `422` for an unknown field with empty answers, empty answers, an oversized revision; a changed revision is skipped; malformed document `404` |
| Reading | list, detail, figures `200`; `limit=0` and oversized offset `422`; malformed identifier `404` |
| Isolation | another student: `404` on read and delete, empty list; teacher `403` |
| Switch off | saving and reading `404`; the three deletions `204`; teacher `403` |

Server log: the save and delete lines carry identifiers and counts only; no option, result or score; no traceback.

This run predates the corrections of the review (log lines of attempts removed by the limit, copy and frontend changes). No route or status changed with them; the integration suite covers the added log line.
