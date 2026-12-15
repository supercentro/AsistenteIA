## Context

The bank of `practice-question-bank` holds `draft` and `published` questions with their source fragments. Its routes are for the owning teacher. The student frontend has the subject list and the chat. Enrolment scoping already exists (`SubjectRepository.get_for_student`). The API database role already reads the practice tables.

## Goals / Non-Goals

**Goals:** let an enrolled student practise with published questions, keeping nothing about them.

**Non-Goals:** attempts, progress, scores over time, recommendations, teacher visibility of use, any model call, a schema change.

## Decisions

- **D1. Grade in the browser; send the correct option with the question.** The alternative, a route that receives the chosen option, would give the server every answer, one log line or one later feature away from a learning record. The cost: a student can read the correct option in the network tab. Acceptable for practice without a grade.
- **D2. Two read-only routes, apart from the teacher's.** `GET /subjects/{subject_id}/practice` (documents with published questions: id, filename, count) and `GET /subjects/{subject_id}/practice/{document_id}` (their questions). A separate response schema, so a field added to the teacher's view cannot reach students by accident. The queries filter by enrolment and `published` in the repository.
- **D3. A second switch.** Teachers can build and review a bank with nobody else seeing it. Order of checks: authentication (`401`), role (`403`), switches (`404`), enrolment and document (`404`).
- **D4. Sources as in the chat:** filename, page and a fragment of at most 300 characters. Students already see these in cited answers.
- **D5. The server checks the consent** (owner decision): `has_current_consent`, `403 CONSENT_REQUIRED`, as for the chat. Order: `401`, `403` role, `404` switches, `403` consent, `404` enrolment and document. The read uses the user row of the request; a withdrawal that commits during the read may still be answered, which sends nothing anywhere.
- **D6. The page shows how many of the answered questions were right,** for that visit only, never stored (approved).
- **D9. The teacher's notice** says who sees the published questions, according to the frontend switches. The backend decides, so the two can disagree only by configuration.
- **D7. Questions in the stored order, all of the document (at most 100).** No random selection, paging or timer in this slice.

- **D8. Suggestions are a pure function of the answers in memory.** Topics come from the record each question keeps (title and pages at generation); a question generated from the whole document has none and only contributes pages. No mapping to the current topics: it would mix a later definition with older questions. Thresholds 3 answers and half wrong are a choice without pedagogical validation, stated as such.

## Risks / Trade-offs

- **A wrong question reaches a student** (TD-104: validation does not check truth; the quality is NO-GO). → Publication by the teacher, the notice on screen, both switches off, fictitious data only. Enabling needs a GO and is not part of this change.
- **Questions published before `practice-question-integrity`, or edited by hand, may hold links or "all of the above".** → Shown as plain text; the teacher owns what is published.
- **Few questions carry a topic.** The bank is often generated from a whole document, so the topic list can be empty while pages are listed. → The screen says so only by showing pages.
- **A suggestion read as a diagnosis.** → Wording about this practice, the small-sample notice, nothing kept.
- **A new student route widens who can reach document text.** → Only fragments cited by published questions; negative tests for every other case.
- **A published question changes while a student practises.** → The page keeps what it read; the next visit reads again.

## Migration Plan

No migration. Ships switched off. Rollback: revert the Pull Request.

## Open Questions

None.
