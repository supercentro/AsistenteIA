# Independent adversarial review (2026-12-10)

Separate subagent, clean context, static reading only.

First pass: **FAIL** on one Major (the delta did not modify `frontend-session-auth`); no code defect or data exposure found.

| severity | finding | outcome |
|---|---|---|
| Major | missing delta of `frontend-session-auth` | added |
| Minor | an account without its password can only be removed with SQL | documented (guide, TD-097) |
| Minor | the production ban on administrators is only a procedure | documented as such; **owner's decision** |
| Minor | a route declared public, a mount or a websocket would escape the classification test | pinned |
| Minor | a missing subject tried on one route only | tried on every refused route |
| Minor | the privilege test re-applied the grants before checking | checked before |
| Minor | stale two-role wording | corrected; two spec texts left for the sync (see tasks) |
| Minor | evidence pending | these reports; the final run was completed on 2026-12-11 |

Second pass: **PASS WITH GAPS**, no open Blocker or Major.
