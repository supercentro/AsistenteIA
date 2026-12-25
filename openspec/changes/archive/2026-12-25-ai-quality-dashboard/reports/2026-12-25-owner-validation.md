# Owner validation on the local environment (2026-12-25, after archive)

## Approval

The owner confirmed on 2026-12-25 the manual validation of the four views of the AI quality
dashboard (Resumen, Ejecuciones, Comparativas, Detalle por caso), in the light and dark themes, on
the local environment served on port 5173, as a visual and functional approval. No further
modification was requested.

The manual validation is the owner's. The implementing agent did not see the screens with an
administrator session on that environment (the account uses a second factor) and keeps no capture
of it.

## Environment

- Code at `main` f3c67b1; `AI_QUALITY_DASHBOARD_ENABLED` and `VITE_AI_QUALITY_DASHBOARD_ENABLED` on,
  by the owner's authorisation; database at revision 0019, no migration, no image built.
- Backup taken before the update: `asistenteia_code_update_20261225T212639Z`.

## Checks by the agent on that environment, without signing in

- Every database table identical before and after the update, model usage records included.
- Every other variable of the backend and frontend containers unchanged.
- The three `/admin/rag-quality` operations are published and answer 401 to an anonymous caller.
- Read inside the running backend: both stored runs with 32 cases each; DeepEval with 28 answered,
  4 abstentions and label agreement 29/32; RAGAS and DeepEval reported as not comparable.
- No evaluation was run and Gemini was not called.

## Not covered by this approval

TD-120 stays `open`: validating the screens is not an acceptance of the limits it records.
