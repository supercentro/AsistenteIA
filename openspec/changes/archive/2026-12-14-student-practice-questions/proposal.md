## Why

A teacher can already generate, review and publish practice questions, but no student can use them. `docs/base-standards.md` section 8 plans their use by students for self-assessment, formative only.

## What Changes

- An enrolled student sees, per subject, the documents that have published questions and practises with them: one question at a time, immediate feedback, explanation and source.
- A summary of the visit: answered, right and wrong, percentage, the topics worth reviewing according to the wrong answers, and the pages and fragments to review, by fixed rules in the browser and without AI.
- The student must have the current consent; the server checks it.
- The answer is checked in the browser. It is not sent to the server, not stored and not logged: no attempts, history or progress over time.
- A new switch, `STUDENT_PRACTICE_ENABLED` (frontend `VITE_STUDENT_PRACTICE_ENABLED`), off by default, that only takes effect together with `PRACTICE_QUESTIONS_ENABLED`.
- Two read-only student routes. No model call. The only change for the teacher: the notice of the bank page no longer says that students do not see the questions when their practice is on.

**Out of scope:** storing attempts, results or progress, grades, ranking, recommendations that last beyond the visit or use a model, anything a teacher can see about who practised, generation by students, the institutional assistant, real students, and enabling either switch.

**Scope:** the use for self-assessment is the planned extension of section 8. The suggestions of the visit were authorised by the owner on 2026-12-14; section 8 and `openspec/config.yaml` record that decision (updated in this change, with the owner's approval). It does not authorise enabling the capability: the quality of the questions is still **NO-GO** and the human grading is pending (TD-104). Development goes on under the owner's acceptance of 2026-12-14.

## Capabilities

### New Capabilities
- `student-practice`: what an enrolled student can read of the published questions, and how they practise with them.

### Modified Capabilities
- `practice-question-bank`: the statement that no student route returns a question changes to "no route of the teacher's bank"; the student routes are those of `student-practice`.

## Impact

- **Authorization and isolation:** first time a student reads this content. Role `student`, enrolled in the subject, published questions only, document of that subject; everything else is the same `404`.
- **Personal data:** nothing new is collected or stored. The access log keeps method, path and status, as for any route.
- **External services:** none; Gemini is not called.
- **Code:** a student endpoint, service and repository reads; settings; a page and its link in the frontend.
- **Contracts:** `docs/api-spec.yml` (two routes, two schemas). `docs/data-model.md` does not change: no migration and no new database grant is expected.
