# Independent adversarial review

2026-12-15. Separate subagent, read-only, static. Verdict: **FAIL** (no blocker; three major). No functional authorization defect was found: every read and delete is scoped by student.

| # | Severity | Finding | Resolution |
|---|---|---|---|
| M1 | Major | Isolation between subjects and documents not proven by a test | Tests added for two subjects and two documents. Mutation check: removing each filter (delete subject, delete one, history, read, limit per document) makes a test fail |
| M2 | Major | Declared concurrency tests missing | `test_practice_assessment_races.py`: withdrawal, unenrolment and account deletion, both orders. Mutation check: removing the consent re-check under lock, or the shared lock, makes tests fail |
| M3 | Major | Privacy text of `2026-12-v1` incomplete | Purpose, where each deletion is, account deletion and unenrolment corrected. **The text needs the owner's approval** |
| m1 | Minor | Practice editable while saving; overlapping attempt after a lost response | Frozen while the request is pending; a warning when the outcome is unknown. A second attempt is still possible if the student saves again after answering more |
| m2 | Minor | Result kept in the mutation cache | `gcTime: 0` |
| m3 | Minor | Deadlock at the limit against a document deletion | Accepted as residual risk, TD-106 (9); not tested |
| m4 | Minor | Focus lost on changing history page | Previous page kept while reading |
| m5 | Minor | List or selection stuck after a failed deletion | Reset after success or failure |
| m6 | Minor | Equal accessible names within a minute | Times with seconds |
| m7 | Minor | Design D7 and task 2.1 contradicted D15 | Corrected |
| m8 | Minor | Attempts removed by the limit not logged | Logged after the commit |
| q1 | Question | `prompts.md` and the archived report are unrelated edits | Requested by the owner (documentation discrepancies); a separate commit is recommended |
| q2 | Question | `crypto.randomUUID` needs a secure context | Replaced by a version 4 key from `crypto.getRandomValues` |

## Re-check

The same reviewer checked the corrections, read-only and static. **Verdict: PASS WITH GAPS**; M1, M2 and M3 closed, no new defect. It did not run tests or repeat the mutation checks. Its optional wording remark (per-attempt deletion also needs the current consent) was applied afterwards. The policy text still needs the owner's approval.

## Second re-check: warning before the oldest attempt is removed

Owner condition of 2026-12-15 (the student is informed before the oldest of 50 attempts is removed). New: `document_id` filter on the history list, a count read in the save panel, a warning and a button that names the removal. The same reviewer, read-only and static: **Verdict PASS**, no blocker, major or minor. Isolation holds (the filter is an extra condition; student and subject stay mandatory), a malformed identifier gives 422, a stale count is harmless because the server stays the authority, and the button cannot stay disabled after a failure. It ran nothing.

Mutation check by the implementer: removing the `document_id` filter from the list makes the limit test fail (`51 == 50`). The same filter in `total` is covered by the same assertions but was not mutated separately.

Deviation: the backend filter was written before its test (the frontend tests were written first and failed: 2 failed); compensated by the mutation check above.
