# Adversarial review of group 8

- Date: 2026-12-26
- Reviewer: separate subagent that did not write the code. No network, Docker or `.env`; no tracked file changed.

## Round 1: FAIL

| id | severity | finding | resolution |
|---|---|---|---|
| B1 | blocker | answers with content classed `abstention` | closed list of endings, more joiners, what is lacking must be said; tests added |
| M1 | major | legitimate negations classed `abstention` | bare «La información» needs «sobre» or «acerca de» |
| M2 | major | a whole run could be left out of calibration | run record `pipeline-runs.json` checked by the shipped-data test |
| M3 | major | each metric could use other runs | one set of runs per series |
| M4 | major | the ledger still authorised 62 requests | authorised figure lowered to 238 |
| M5 | major | a retry could take a planned request | the retry counts what is still planned |
| m1 | minor | a lost second attempt was not recorded | mark kept on resume |

Found while fixing, by the offline rehearsal and the implementer: DeepEval settings lacked `abstention_rule`,
and a resume that sent nothing produced an invalid result file.

## Round 2: FAIL

| id | severity | finding | resolution |
|---|---|---|---|
| M6 | major | two run directories of one name erased each other's record | each run has an id in `run.json` |
| m3 | minor | short content behind a refusal wording | parentheses with digits, dashes and «e» are content; clause forms in TD-121 |
| m4 | minor | plain refusals in other words judged as partial | more leads and endings; the rest in TD-121 |

## Round 3: PASS WITH GAPS

No blocker or major open. Accepted gaps, recorded in TD-121 (10): the rule is lexical; a refusal whose content
comes as a clause still reads as an abstention, and an unlisted wording reads as a partial refusal or an answer.
