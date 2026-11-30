# Step 0: authorisation to implement (2026-11-30)

The owner, on 2026-11-30:

- approved the current OpenSpec artifacts to start the implementation;
- authorised the public frontend variable `VITE_TEACHER_RECOMMENDATIONS_ENABLED`, off by default
  (design D6);
- decided that each practice idea goes inside its suggestion, with its basis explicit (D3);
- approved the Spanish copy of D8 **provisionally**, subject to a final review;
- required deterministic, read-only suggestions with no model, no persistence and no individual
  profile; no generated exercise and no action on students; the two bases kept apart;
- authorised frontend code and the documentation strictly needed; **no** change to backend,
  contracts, database, infrastructure, architecture, skills or **standards**; no commit, push, Pull
  Request, merge, deployment or archive; no use with real students.

**Consequence of "no change to standards":** task 2.2 asked to list the variable in
`docs/frontend-standards.md` §5. That file is **not** edited; the approval is recorded here and the
divergence is reported. `docs/base-standards.md` §8 and `openspec/config.yaml` keep the wording
written at planning, which says "implementation not yet".

Branch `feature/teacher-pedagogical-recommendations` at `origin/main` `94c79a2` (fetched this day),
worktree `AsistenteIA-f7`; `git status` shows only the change folder and the two scope files.
Dependencies: `node_modules` copied from a sibling worktree with an identical `package-lock.json`.

## Later authorisation (2026-11-30, after the final report)

The owner authorised the three documentation edits that the limit above had left stale, and asked to
keep everything else without commit: `docs/base-standards.md` §8 and `openspec/config.yaml` now say
that the experimental implementation is authorised, and `docs/frontend-standards.md` §5 lists the
fifth public variable. No other standard changed. The Spanish copy was not approved by this.

## Final copy approval and publication (2026-11-30)

The owner wrote: «Apruebo los textos finales; hacé el commit y abrí el PR.» The approved texts are
the ones implemented (`strings.recommendations`, locked word for word by a test), including the
changes made after the review. The alternative offered for «Que se consulte mucho muestra interés,
no dificultad» and «por interés» was not adopted: those texts stay. Merge, deployment, archive and
any use with real students are not authorised.
