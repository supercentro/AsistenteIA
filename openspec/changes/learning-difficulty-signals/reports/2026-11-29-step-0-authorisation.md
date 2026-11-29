# Step 0 - Branch and authorisation

- Date: 2026-11-29
- Change: learning-difficulty-signals

## Branch

`feature/learning-difficulty-signals` created from `main` (f57bc46) as the worktree
`AsistenteIA-feature4`, because the main stack and the old demo mount the main folder. The change
folder, still unversioned, was copied there (identical copy). The copy in the main folder is left as
it was and is stale from this point. `git status` showed only the change folder.

## Owner authorisation (request of 2026-11-29, in chat)

| Item of task 0.2 | Basis in the request |
|---|---|
| Authorisation to implement | implement Feature 4 in this branch, as an experimental capability |
| Two new settings | `TEACHER_SIGNALS_ENABLED` and `VITE_TEACHER_SIGNALS_ENABLED`, off by default |
| Signal | explicit declarations of non-understanding first; follow-up chains later |
| Analysis | transient, in memory, of fictitious questions, only for aggregate signals; no new individual profile; no question text or student identifier shown |
| Validation by proxy | accepted as preliminary technical evidence; limited coverage accepted as a functional restriction |
| Pedagogical validation | stays pending before use with real students |
| Wording of DD9 | "prepare the Feature 4 adjustments described in DD9"; no general profiling exception; any exception limited to this experimental treatment with explicit scope and conditions |
| Spanish copy | to be presented for approval before the feature is finished |

Not given by an explicit sentence, taken from the decisions above and to be confirmed with the review
of the diff: the deferral of the legal opinion (R-D10) to real data, and the roadmap divergence (the
roadmap names three kinds of rule; only declarations are implemented).

Not authorised: commit, push, Pull Request, merge, deployment, archive, enablement, real data,
changes to infrastructure, secrets or GitHub Actions, calls to Gemini, writes to persistent databases.

## Documents changed

`docs/base-standards.md` §8 and §9.4, `docs/backend-standards.md` §9, `docs/frontend-standards.md`
§5, `docs/data-model.md`, `docs/roadmap.md` (Feature 4, R-D1, R-D10), `openspec/config.yaml`. No
change outside the scope of this capability. `readme.md` and `prompts.md` not touched.
