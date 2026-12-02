# Owner decisions and resolution of the first adversarial review

- Change: `student-learning-profile` (planning only). Base `origin/main` `3ce5055`, local worktree, nothing committed. No code, migration, database, environment or Gemini call.
- The text of the owner's message of 2026-12-02 is in the session transcript; the lines below are its decisions, copied as written.

## Decisions approved by the owner (literal lines)

- Q1: alcance exclusivamente experimental, desactivado por defecto y con datos ficticios; registrar expresamente R-D1, R-D7 y R-D10.
- Q3: consentimiento vigente y aviso explícito al guardar preferencias.
- Q4: conservar provisionalmente la versión de política actual, sin habilitar estudiantes reales.
- Q5: eliminar preferencias cuando el estudiante se desinscribe, evitando su reactivación silenciosa.
- Q6: exigir consentimiento vigente para guardar o modificar preferencias.
- Q10: aprobar el diseño de la tabla y migración 0011, sin ejecutarla.
- M1: mantener accesible la eliminación de preferencias aun con el interruptor desactivado.
- M3: establecer garantías transaccionales y pruebas de concurrencia.
- PUT: respuesta 200 con la representación actualizada; 404 ante falta de acceso y 403 ante ausencia de consentimiento.
- Mantener la eliminación global de preferencias.
- Evitar instrucciones que incorporen conocimiento externo o numeración confundible con citas.

## Resolution of the findings of the review (PASS WITH GAPS, no Blocker)

| # | Finding | Resolution |
|---|---|---|
| M1 | With the switch off nobody could see or delete stored rows | Resolved: the two deletion routes work with the switch off (spec requirement 1, design P6). Open: Q11 (does the account action stay visible when the interface build has the switch off) and Q12 (the routes need the table) |
| M2 | Rows survived unenrolment and came back silently | Resolved by Q5: removed with the unenrolment in the same transaction; the "active preferences" indicator is not needed. Delete-all stays by decision |
| M3 | "Unenrolled while writing: 404, no record" was not guaranteed | Resolved: `PUT` takes the advisory lock, then the shared lock of the user row, then checks and writes (design P13, spec requirement "serialised"); the matrix of concurrency tests is in task 1.1 |
| M4 | R-D1, R-D7 and R-D10 were not recorded for this slice | Resolved in the artifacts (design table, proposal); the edits of `docs/roadmap.md`, `docs/base-standards.md` §8 and `openspec/config.yaml` and the debt row are tasks 0.5 and 7.1, done at implementation |
| m1 | `PUT` code, body, missing key and check order not stated | Resolved: 200 with the representation, missing key is null, order role, switch, consent, enrolment (design P4, spec) |
| m2 | `detailed` and `step_by_step` could add outside knowledge or look like citations | Resolved: sentences rewritten (design P2), a spec requirement and tests (tasks 3.2); Q9 asks for the final wording |
| m3 | Registries and tests missing from the lists; inventory unproven | Resolved: tasks 1.3 (spike) and 1.4 list `test_endpoint_commits`, `test_fetched_value_columns`, `test_api_contract`, `test_least_privilege_coverage`, and the new sibling check |
| m4 | No guard for the new `delete` statements | Resolved: syntax-tree test requiring a `student_id` predicate, with mutation (spec, task 1.4) |
| m5 | "The three actions" requirement became false | Resolved: renamed and modified (`frontend-account-privacy` delta); the sync simulation applies the rename |
| m6 | Keeping `2026-10-v1` means earlier acceptors never saw the new text | Registered: debt row "raise the version before real use" (task 7.1); the notice at every save (Q3) is the informing point |
| m7 | The fake-model evaluation proves nothing for the preferences-on path; Q8 had no criterion | Resolved: forced-preference run for the mechanics (task 3.4), the report must say it does not measure a real model; criterion proposed in design P10.5 (Q8 stays open) |
| m8 | `backend-standards.md` §6 and §10 and `prompts.md` missing | Added to task 7.1, each only with the owner's approval |

## Still open (none blocks the start of Pull Request 1 except as stated)

| ID | Question | Blocks |
|---|---|---|
| Q2, Q9 | option set; final wording of the sentences | the merge |
| Q7 | two Pull Requests | nothing |
| Q8 | real-model comparison and its margin (5 percentage points proposed) | any use outside development |
| Q11 | visibility of the delete-all action when the interface switch is off | the frontend Pull Request |
| Q12 | deletion routes when the table does not exist | nothing (recommended: accept and document) |

## Checks of the corrected artifacts

`openspec validate student-learning-profile --strict` valid; `openspec validate --all --strict` 34 of 34; simulated sync in a throwaway copy: +23 added, 2 modified, 1 renamed, `validate --all --strict` 35 of 35 afterwards.

## Second adversarial review (new independent reviewer, read-only): PASS WITH GAPS, no Blocker

It confirmed M2, M4 and m1 to m8 as resolved (M1 and M3 partial) and found four Majors and seven minors, all documentary. Corrections made in the artifacts, without changing any decision of the owner:

| # | Finding | Correction |
|---|---|---|
| F1 | Unenrolment always needs the table and the grants, so the claim that the code can be deployed before the migration with the switch off was false | Design P6 and the migration plan now say the migration and the grants come first, always; Q12 widened (unenrolment and the deletion routes answer 500 without them) and reclassified as a deployment-order condition; task 1.2 tests unenrolment after the migration |
| F2 | M3 was only partly closed: unenrolment against account deletion (cascade order not chosen by the code) could deadlock | The pair is added to the spec, to task 1.1 and to design P13, with the fallback (the unenrolment takes the user row `FOR KEY SHARE` first) if the test fails; the order of the two deletes is not a fix |
| F3 | The account-page spec pre-decided Q11 | The scenario no longer mentions the interface switch; the spec defers to Q11, which blocks the frontend Pull Request |
| F4 | No failure scenario for the read of the preferences, the model or the vector search | New requirement in the `rag-chat` delta: a failed read is a documented 500 or 503, never swallowed; model and search failures classified as before |
| F5 | `updated_at` and `id` defaults unclear | Server defaults stated (design P3); the spike tests the `ON CONFLICT DO UPDATE` privileges |
| F6 | The preference delete in the unenrolment: savepoint and condition | Stated in design P7 and tasks 1.4 and 2.2; the tripwire allows it there |
| F7 | The exploration report carried the first design | Marked as superseded in part |
| F8 | Rows surviving a restore or a rollback could be applied again on re-enrolment | New question Q13 (debt now, or ignore a row older than the enrolment) and a debt line |
| F9 | `brief` could drop citation markers; `detailed` could invite inference | `brief` now says to keep marking the blocks used; the sentence table is tested by exact snapshot; the final wording stays Q9 |
| F10 | The deletion tripwire was described as enforcing | Wording changed to best effort, with a debt line |
| F11 | Delete-all against a concurrent `PUT` not covered | Scenario and test case added |

The reviewer also noted that no rate limit is proposed for `PUT` and the deletions (new question Q14, recommended: none in this slice) and that no code guard prevents real students from using the feature (the switch, the policy and the debt rows are the controls).

## Checks after the corrections

`openspec validate student-learning-profile --strict` valid; `openspec validate --all --strict` 34 of 34; simulated sync in a throwaway copy: +24 added, 2 modified, 1 renamed, `validate --all --strict` 35 of 35. **These corrections were not read again by a third reviewer.**
