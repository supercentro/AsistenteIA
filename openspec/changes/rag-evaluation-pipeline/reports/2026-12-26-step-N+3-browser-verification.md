# Step N+3 Report - browser verification

- Date: 2026-12-26
- Change: rag-evaluation-pipeline
- Agent: Claude Code (claude-sonnet-5-6)

## Real browser (Playwright MCP)

Own Vite server on 5299, disposable API on 18071 with a temporary copy of the application (never the
repository) holding one synthetic later DeepEval run: one answered case turned into an abstention and one
removed with `answer_call_failed`. Administrator sign-in with password and TOTP.

- Resumen: the later run reads «Regresión», «Ejecución incompleta», «Umbrales sin calibrar».
- Ejecuciones: «Respuestas perdidas: ans-ia01 (se abstuvo)», «Casos ausentes: ans-ia02 (falló la llamada)»
  (`kan8f2-ejecuciones-motivos.png`).

Errors of the test data, not of the code: a CORS variable written as JSON, a manifest entry without
`presentation`, and aggregates not recomputed in the synthetic file (its history reads «28 de 28 puntuadas»).

## Committed suite (mocked API)

`npx playwright test mocked` against the own server: 170 passed. The other 11 specs need a real stack and were
not run.

## Cleanup

Browser closed, servers stopped, ports free, temporary copy removed, Docker resources as before.
