# Step N+3: end-to-end verification, 2026-12-10

Playwright **CLI** (not the MCP server: the stack runs inside a disposable container). Linux image built from the test image with Node 24 and Chromium 1.64.1; PostgreSQL 15 with pgvector, one fresh cluster per run, restricted roles created by the real `db-bootstrap` and `db-migrate`.

- Walk of the flow with a screenshot of the final screen: the answer is the sentence of the uploaded file followed by `[1]`, labelled "Material citado en la respuesta", with the source `apuntes-<run>.txt` and the snippet containing the random token.
- `npm run test:e2e` without `E2E_REAL_BACKEND`: 46 passed, 11 skipped (the real-backend specs, the 2 new ones included).
- Frontend lint, format, types and API types: clean (on an LF copy of the sources).
- Five consecutive local runs on the final version: see the table in the step N+1 report.
- Not proved here: any run on GitHub Actions.
