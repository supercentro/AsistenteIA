## Why

Practising with published questions (`student-practice-questions`) keeps nothing, so a student cannot see how they did before, how they are doing on a topic or what to go back to. The owner asked for saved attempts, server-side correction, history and figures per subject and topic.

## What Changes

- A student may **save** a finished practice of one document, by an explicit action. Practising without saving stays as it is today.
- The server grades the submitted answers and stores the attempt with its answers.
- History of attempts, the detail of one, the comparison of two, and figures per subject and topic with what to reinforce, all by fixed rules.
- The student deletes one attempt, those of a subject or all of them; deleting the account deletes them.
- A third switch, `PRACTICE_HISTORY_ENABLED`, off by default and effective only with practice questions and student practice on.
- A new privacy-policy version that names the saved practice.

## Capabilities

### New Capabilities

- `practice-assessment`: saving, grading, reading, comparing and deleting a student's own practice attempts.

### Modified Capabilities

- `student-practice`: an answer may leave the browser when the student saves; a question carries its revision.
- `account-erasure`: saved practice is deleted with the account.

## Scope and MVP

**This goes beyond what is approved today.** `openspec/config.yaml` and `docs/base-standards.md` section 8 say that stored attempts, progress or history need their own owner decision. Approving this proposal for implementation is that decision, and includes recording it in both files and in `docs/roadmap.md` (R-D1, R-D7; R-D10 deferred for fictitious data only, still blocking real students).

Out of scope: teacher or administrator views, aggregates for teachers, grades, rankings, timers, mastery levels, stored profiles, recommendations beyond the fixed review rules, `student-learning-progress`, `adaptive-learning-recommendations`, any model call, data export, automatic expiry, enabling any switch, real students.

## Impact

- **Authorization and isolation:** new student-only routes; every statement carries the student and the subject. No teacher, administrator, worker or command-line access.
- **Personal data (GDPR):** the first stored record of a student's learning performance. Purpose, consent, access, deletion and backups are covered in `design.md`.
- **External services:** none. No Gemini call; the provider receives nothing new.
- **Database:** migration `0018`, two tables, API role grants.
- **Contracts:** `docs/api-spec.yml`, `docs/data-model.md` (tables, referential actions, data protection, privileges), `docs/development_guide.md`, `docs/technical-debt.md`, privacy text of the frontend, `.env.example` files.
