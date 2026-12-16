# Adversarial review (task 9.2), 2026-12-16

Reviewer: a separate subagent with a clean context, read-only (no edits, no database, no containers), brief in `tasks.md` 9.2. Scope: the uncommitted implementation of `adaptive-learning-recommendations`. Verdict of the reviewer: **PASS WITH GAPS, FAIL until finding 1 was resolved or accepted**. No blocker, no existence leak, no write on read, no model call found.

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | Major | `reinforce` and `look` came from every stored answer, so a topic whose questions were since deleted or withdrawn kept being recommended, and the student could not fix it by practising | **Fixed in code**: a topic is recommended only when its document still has published questions (`practice_recommendations.recommend`). Failing-first tests: unit `test_a_topic_whose_document_has_no_published_question_is_not_recommended` and integration `test_wrong_answers_to_questions_since_withdrawn_are_not_recommended`; mutation of the fix fails both (`2026-12-16-mutation-checks.txt`) |
| 2 | Minor | Wording of `continue`/`start` differs between the spec (saved answer), `api-spec.yml` and the code (saved attempt) | **Fixed**: the spec says saved attempt, as the code and `api-spec.yml` |
| 3 | Minor | No integration test fixes the tie of equal timestamps in `DISTINCT ON` | **Accepted**, TD-111 item 10 (the pure `progress` tie rule is unit-tested; the query orders by attempt id descending) |
| 4 | Minor | No test of a question answered through an attempt of another document of the same subject | **Accepted as untested** (not verified that the save path forbids it); a possible later test |
| 5 | Minor | The log test scans only `app.` loggers | **Accepted**: the path carries only the subject id; no code logs on this route |
| 6 | Minor | Frontend switch on and backend off shows the error state | **Accepted**, TD-111 item 9; the two switches must match |
| 7 | Minor | Wording of the texts after finding 1 | **Closed** by finding 1 |
| 8 | Minor | No `Cache-Control: no-store` on private JSON | **Accepted**, TD-111 item 7 (TD-110 item 8; no route of the application sends it) |
| 9 | Minor | Trailing whitespace in a report | **Fixed** |
| 10 | Question | An edited question keeps its old wrong answer for `reinforce` and can also be `continue` | **Accepted** as the spec's rule (same as the cumulative figures), TD-111 item 8 |

Open blockers or majors after the fixes: none. Archiving remains a decision of the owner.

**Superseded on 2026-12-16:** a focused review found that the fix of finding 1 is incomplete and a Major is open; see `2026-12-16-focused-review-and-disposable-cases.md`.
