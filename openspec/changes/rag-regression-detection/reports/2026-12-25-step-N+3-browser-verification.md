# Step N+3 Report - browser verification

- Date: 2026-12-25
- Change: rag-regression-detection
- Agent: Claude Code (claude-sonnet-5-6)

## Real browser (Playwright MCP) against the disposable stack

Own Vite server on `localhost:15261`, API on `127.0.0.1:18061`, administrator sign-in with password and TOTP.

1. Shipped data: Resumen shows «Referencia» and «Umbrales sin calibrar» on both engines; nothing reads as
   satisfactory. No console error.
2. Two synthetic later runs, added to a temporary copy of the application (never to the repository):
   - DeepEval with one answered case turned into an abstention: «Regresión», «Respuestas perdidas: ans-ia01».
   - RAGAS with one case removed: «Ejecución incompleta», «Casos ausentes: follow-08», never «Regresión».
3. After the fix of review finding M4, Resumen shows both later runs next to their references.

A first synthetic file was rejected as unreadable because it carried `withheld`, a field of the API answer and
not of the file format: an error of the test data, not of the code.

## Committed suite (Playwright Test, mocked API)

`E2E_BASE_URL=http://localhost:15261 npx playwright test`: 172 passed, 16 skipped, after the last change.
`admin-quality.mocked.spec.ts` covers the reference state, a regression and an incomplete run in both themes,
at desktop and phone width, with the accessibility scan.

## Cleanup

Browser closed, own servers stopped by task id, ports 15261 and 18061 free, temporary copy and secrets removed.

## Visual evidence (in this folder, also attached to KAN-8)

| File | Source |
|---|---|
| `kan8-datos-reales-resumen.png` | Disposable real stack, the two shipped runs |
| `kan8-resumen-claro.png`, `kan8-resumen-oscuro.png` | Final code, mocked API, synthetic later runs |
| `kan8-ejecuciones-claro.png`, `kan8-ejecuciones-oscuro.png` | Final code, mocked API, synthetic later runs |

The mocked captures were taken with a temporary Playwright script that is not committed.
