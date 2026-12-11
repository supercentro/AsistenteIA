# Adversarial review - llm-usage-dashboard

- Date: 2026-12-11
- Reviewer: independent subagent with a clean context, read only; it executed no backend code.
- First verdict: **FAIL** (2 Blockers, 1 Major).

| # | Severity | Finding | Resolution |
|---|---|---|---|
| B1 | Blocker | No role-bound scenario for the new route; `test_least_privilege_coverage` would fail | Scenario added |
| B2 | Blocker | The five new settings missing from `API_ONLY`; `test_worker_settings` would fail | Added |
| M1 | Major | With metering off the budget read as "within" | `recording` in the response, no limit `within`, notice on screen, spec, contract and tests |
| m1 | Question | A day with one call is that call | Recorded as TD-098, owner decision pending |
| m2 | Minor | TD-095 understated the exposure | TD-095 extended |
| m3 | Minor | Retention message on 422 could never show | One message that names the retention |
| m4 | Minor | Monthly state can differ from the command | Documented |
| m5 | Minor | Invalid optional numbers stop the API with the dashboard off; the command accepts `inf` | Documented; the command is unchanged |
| m6 | Minor | Tokens per day did not show unmeasured calls | Column added |
| m7 | Minor | Stale docstring and design text | Corrected |
| m8 | Process | Backend not executed | Executed later that day (Step N+1 and N+2/N+3 reports) |

## Closing pass (same reviewer, after the backend run)

Read only; it ran `ruff` and `openspec validate`, and took the test results from the reports. Earlier findings confirmed fixed or recorded. No Blocker or Major. Verdict: **PASS WITH GAPS**.

| # | Minor finding | Resolution (after the pass, not re-reviewed) |
|---|---|---|
| N1 | The wiring of `recording` had no test | Integration assertions for both settings; mutation caught |
| N2 | The Step N+1 report named a missing "Final gates" section | Section added; the final run was completed later (Step N+1 report) |
| N3 | No red run of the role tests; no mutation for an identifier in the response, the tokens column or the notice; stale line in the mutation file | Red run recorded, three mutations caught, assertion on the column added |
| N4 | This report was stale | Updated |
| N5 | The spec says "no individual records", yet a day with one call is that call | Requirement reworded with the owner's approval; no minimum group. TD-098 stays open for real data. Design risk row made exact |
| N6 | TD-095 did not separate what B4 approved from what is pending, and understated the impact | Reworded |

The reviewer accepts neither TD-095 nor TD-098. TD-095 does not depend on the switch (the grant is applied by migration or `db-grants`): owner decision before merge, and in any case before the grant reaches a persistent database. TD-098 blocks activation, not the pull request.

Owner decisions after this pass (2026-12-11): TD-095 provisionally accepted for development and the pull request with fictitious data only, still open; TD-098 reconciled in the specification and proposal (stored records against aggregated figures, no change of behaviour, no minimum group; approved by the owner), still open until its treatment for real data is decided; TD-097 stays open and blocks production administrators.

## Follow-up: budget states after the review of pull request #79

The automated review of the pull request found that both limits could read `within` with unknown consumption; both were reproduced. The owner approved the criterion and the fix.

| Pass | Verdict | Findings | Resolution |
|---|---|---|---|
| 1 | **FAIL** | B1 generated API types stale; B2 two ruff line lengths; m1 a partly known call unexplained on screen; m2 a false `cannot_be_checked` with a price of zero; o1 purged rows (earlier behaviour); o2 spec wording | B1, B2, m2 (tests first), o2 fixed; m1, o1 recorded as TD-099 |
| 2 | **PASS WITH GAPS** | No Blocker or Major. m1/o1 not yet in the debt register; task 2.3 wording; with a free model an unmeasured call reads within and USD 0 while the card says one call is not in the cost and the period shows the cost as unknown (cosmetic, no false state) | TD-099 added and task reworded after the pass; the cosmetic point left as is |
