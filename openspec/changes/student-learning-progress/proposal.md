## Why

`practice-assessment` lets a student keep their practice and read the history of attempts, the comparison of two attempts and cumulative figures per subject and topic. What a student cannot yet see is **how their results change over time** for a document, **how much of the question bank they have covered**, or **where they stand across all their subjects**. The owner asked to plan the follow and display of the student's academic progress on top of what exists, and to leave a sound base for the later `adaptive-learning-recommendations` without building or anticipating it.

## What Changes

- **Evolution of a document:** the series of the student's saved attempts of one document, with the result of each attempt (session) and the cumulative result after it, drawn as a chart with an equivalent table.
- **Coverage of a document:** how many of its currently published questions the student has already answered at their current revision.
- **Overview of the student:** every enrolled subject where the student has saved practice, with attempts, last practice date and the cumulative figure of the subject.
- **A neutral statement of change:** the difference in percentage points between the first and the latest cumulative figure, only with at least 3 attempts, with no judgement on the person.
- A fourth switch, `LEARNING_PROGRESS_ENABLED`, off by default and effective only with the three practice switches on.
- Everything is **derived on reading** from the attempts already stored. No table, no migration, nothing stored, no model.

## Capabilities

### New Capabilities

- `student-learning-progress`: the student's own evolution, coverage and overview, derived from their saved practice.

### Modified Capabilities

None. `practice-assessment` keeps its stored data, routes and rules; the new routes only read what it stores. Deleting attempts, documents, subjects or the account already removes what the new views read, so `account-erasure` does not change.

## Scope and MVP

**This goes beyond what is approved today.** `docs/base-standards.md` section 8 and `openspec/config.yaml` authorise the saved practice, its history, comparison and cumulative figures, and say that any other use of stored results needs its own owner decision. A series over time, a coverage count and a cross-subject overview are new uses of those results by the same student. Approving this proposal for implementation is that decision, and includes recording it in both files and in `docs/roadmap.md` with the wording proposed in `design.md` (D10). Until then nothing is edited outside this change.

Out of scope, by decision of the proposal: any view for teachers or administrators, aggregates, rankings, comparison with other students, grades, mastery or level labels, goals, streaks, badges, notifications, a stored profile or any stored derived value, recommendations of what to practise (`adaptive-learning-recommendations`), any model call, evolution per topic (see D3), data export, a new retention rule, enabling any switch, real students.

## Foundation for `adaptive-learning-recommendations`

This change prepares it only by being a clean, read-only layer: a pure module that turns stored answers into series, one service and one switch that can be reused or left alone. It stores nothing a recommender could read and contains no ranking or suggestion of what to practise. Whether and how a recommender may use the series is a decision of that change: it is profiling, needs R-D10 and its own owner approval, and is not decided or implied here.

## Impact

- **Authorization and isolation:** new student-only read routes; every statement carries the student, as in `practice-assessment`. No teacher, administrator, worker or command-line access.
- **Personal data (GDPR):** no new personal data is stored; a new reading of the same data by the same person. The current privacy text lists the uses of saved practice and does not name these, so the recommended decision D7 is a new policy version `2026-12-v2` that every student accepts again; the alternative is to keep `2026-12-v1`.
- **External services:** none. No Gemini call, nothing new reaches a provider.
- **Database:** none. No migration, no grants; the API role already reads attempts, answers and published questions (verified in `design.md`).
- **Contracts:** `docs/api-spec.yml` (two routes, and the policy version if D7 is approved), `docs/development_guide.md` (switch), `.env.example` files, the privacy text and wording of the frontend, `docs/technical-debt.md` (limits of the figures), the standards text of D10. `docs/data-model.md` does not change.
- **Open debts untouched:** TD-104 (quality of practice questions), TD-106 (retention and restore of saved practice) and R-D10 stay open; this change inherits their limits and adds no closing claim.
