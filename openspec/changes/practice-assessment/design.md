## Context

`student-practice-questions` sends each published question with its correct option; the browser checks the answer and no route receives one. Bank questions can be edited, unpublished or deleted, and are deleted with their document. A question has a topic only when it was generated from one; topics are replaced as a whole, so their identifiers are not stable. Consent is one policy version, checked before writing personal content; reading and deleting stay open after a withdrawal.

## Goals / Non-Goals

**Goals:** keep what a student chooses to keep, grade it on the server, show it back to them alone, delete it on request.

**Non-Goals:** see `proposal.md`. No derived state about a student is stored.

## Decisions

D1, D2, D3, D4, D7, D8 and D13 approved by the owner on 2026-12-14, with fictitious data only and migration `0018`; the owner asked to define historical integrity (D15), the limit of 50 (D13) and the two kinds of figures (D8).

- **D1. Saving is an explicit action per practice.** After answering, the student presses "save this practice"; a notice says what is stored. No stored preference and no automatic saving. Alternatives: save everything once a new policy is accepted (simpler to use, weaker consent, more data); a permanent opt-in setting (one more table and state).
- **D2. One submission at the end, graded by the server.** The body carries question identifiers, revisions and chosen options; the server decides what is right from the stored questions and ignores anything else. The student already receives the correct option (practice D1), so a score can be prepared by cheating oneself; acceptable without grades. Alternative: the server receives each answer as it is given and withholds the solutions until then. It is stronger, and adds open attempts, abandoned ones and another payload. Choose it if a score is ever to count for anything.
- **D3. Explicit consent of the current version to save.** The policy text gains the saved practice and `PRIVACY_POLICY_VERSION` changes, so every student accepts again before chatting, practising or saving. The attempt records the version it was saved under. Reading and deleting do not require consent.
- **D4. Changed questions are skipped, not guessed.** An answer counts only if the question is published, of that document and at the submitted revision. Others are reported as skipped. If none counts, `409` and nothing is stored.
- **D5. A repeated submission does not duplicate.** The browser sends a random `attempt_key`; unique per student. A repeat returns the stored attempt.
- **D6. What is stored.** Per attempt: student, subject, document, key, policy version, time. Per answer: question reference and revision, chosen option, whether it was right, and the topic title and pages of the question at that moment. No question text, options, explanation or fragment. Totals are derived on reading.
- **D7. History follows the material.** Deleting a document or subject deletes its attempts. Deleting one question keeps the answer's figures; its identifier stays as a historical value (D15) and its text is no longer shown. Alternative: keep attempts of a deleted document as "removed material"; it keeps history, and keeps derived data of material the teacher removed.
- **D8. Figures use the last answer to each question.** Per subject and topic: of the distinct questions answered, how many are right in their latest answer. Every attempt keeps its own score. This avoids counting a repeated question several times; repeating a known question still raises the figure, and the screen says these are practice results. These are the **cumulative** figures; the figures of one attempt are the **session** figures and are labelled apart on screen and in the API. Cumulative figures cover the attempts that are still stored, so deleting or evicting an attempt can change them.
- **D9. Topics by document and title.** A group is (document, topic title of the answer). Questions without a topic form the group "no topic". No mapping onto the current topics.
- **D10. Reinforcement uses the thresholds already approved:** at least 3 distinct questions of a topic and half or more wrong: "reinforce"; some wrong below that: "take a look"; fewer than 3: say there are too few. Never wording about ability. No pedagogical validation.
- **D11. Comparison is of two attempts of the same document,** computed in the browser from their details: score of each, and over the questions both answered at the same revision, those that changed from wrong to right and the reverse.
- **D12. Visibility as conversations.** Reading requires enrolment; unenrolling hides and does not delete; deleting works without enrolment, consent or the switches.
- **D13. Bounds instead of expiry.** At most 100 answers per submission, at most 50 attempts per student and document: saving a new one deletes the oldest (by time, then identifier) in the same transaction, under the lock of the student and the subject; the response says so (`removed_oldest`), and the screen says the limit before saving and, once the document already has 50 attempts (count read with `document_id`), says before saving that the oldest will be removed and names it on the button; the removal is confirmed after. The count can be stale if another tab saves in between, so the server stays the authority and the response still says so. A repeated submission removes nothing, history paginated, saving rate-limited per student. A retention period must be decided before real students; proposal: 12 months.
- **D15. Historical integrity.** A stored attempt never changes: no role can `UPDATE` it, it is graded once, and editing, unpublishing or deleting a question never re-grades it or removes it from any figure. The question identifier is kept as a plain historical value, without a foreign key. The text of a question is shown only while it is still published at the answered revision. The only removals are the student's, the account, the document, the subject and the limit of D13.
- **D14. Same layering, own names.** Router, `PracticeAssessmentService`, `PracticeAttemptRepository`, and a pure module with the figures and rules (`docs/backend-standards.md`, `docs/frontend-standards.md`).

## Data model (migration `0018`)

```
practice_attempts
  id uuid PK
  student_id  FK users        ON DELETE CASCADE
  subject_id, document_id     FK documents(id, subject_id) ON DELETE CASCADE
  attempt_key uuid            UNIQUE (student_id, attempt_key)
  policy_version varchar(20) NOT NULL
  created_at timestamptz      DEFAULT clock_timestamp()
  INDEX (student_id, subject_id, created_at), INDEX (document_id)

practice_attempt_answers
  attempt_id  FK practice_attempts ON DELETE CASCADE
  position smallint           PK (attempt_id, position)
  question_id uuid NOT NULL   historical value, no foreign key (D15)
  question_revision int       >= 1
  selected_option smallint    0..3
  is_correct boolean
  topic_title, topic_start_page, topic_end_page   all null or all set
  UNIQUE (attempt_id, question_id)
  (no student column: it is the attempt's)
```

API role: `SELECT`, `INSERT`, `DELETE` on attempts; `SELECT`, `INSERT` on answers; no `UPDATE`. Worker and command-line roles: nothing. The downgrade drops both tables and their rows.

## API (contract in `docs/api-spec.yml` when implemented)

| Route (under `/api/v1`) | Use |
|---|---|
| `POST /subjects/{subject_id}/practice/{document_id}/attempts` | save and grade; `201`, or `200` for a repeat |
| `GET /subjects/{subject_id}/practice-history` | attempts, newest first, paginated |
| `GET /subjects/{subject_id}/practice-history/{attempt_id}` | one attempt with its answers |
| `GET /subjects/{subject_id}/practice-progress` | figures per subject and topic |
| `DELETE /subjects/{subject_id}/practice-history[/{attempt_id}]` | delete one or those of the subject |
| `DELETE /users/me/practice-history` | delete all |

Check order for saving: `401`, `403` role, `404` switches, `403 CONSENT_REQUIRED`, `404` enrolment and document, `409`. Unknown, foreign and malformed identifiers give the same `404`. Writes follow the lock order of the preference service (student and subject, then the user row), so a withdrawal, unenrolment or account deletion cannot interleave.

## Future changes

`student-learning-progress` can build on the stored answers and the pure figures module. `adaptive-learning-recommendations` would use them to choose what to practise: that is profiling, needs R-D10 and its own owner decision, and nothing here prepares a stored profile for it.

## Risks / Trade-offs

- **A record of performance is sensitive and invites new uses.** → No teacher access, no aggregates, no derived state; any other use needs a new decision.
- **A wrong question now leaves a lasting wrong mark** (TD-104, quality NO-GO). → Switches off, fictitious data only; the student can delete; a later correction by the teacher does not change what was already saved, and the screen says so.
- **Most questions may have no topic,** because banks are often generated from a whole document. → Figures per subject and document still work. Improving topic assignment would be a change to generation.
- **Deleted data survives in backups.** → A restore must repeat deletions from the deletion log lines, which carry identifiers only; to be written in the recovery procedure.
- **New policy version interrupts every student once.** → Expected; needs the text approved by the owner. A legal opinion is still missing (TD-064, R-D10).
- **Teacher deletes a document and students lose history.** → Accepted in D7; the deletion notice says that saved practice of it is removed, without saying whether any exists.

## Migration Plan

Additive migration, switch off. Rollback: switch off; downgrade only if the stored rows may be lost. Applying it to the local database is a separate authorisation with a backup.

## Open Questions

The owner decisions: D1, D2, D3, D7, D8, D13 (limits and retention).
