# Adversarial review (task 9.2)

Independent subagent with a clean context, read only, procedure of the `adversarial-review` skill. It did not run the suites or a browser.

## First pass: FAIL (2 major)

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | Major | «Ninguno» in the error column where nothing was classified (all RAGAS cases; DeepEval `follow-08`, whose classification failed) | Fixed: `classification` in the case response, `not_classified` in the manifest derived by test from the trial report, spec scenario added |
| 2 | Major | A well-shaped impossible date in one file made the whole list answer 500 | Fixed: the stored model rejects it and the file counts as unreadable |
| 3 | Minor | History joins runs that could not be compared (needs a second run) | TD-120 (6), precondition of the procedure to add a run |
| 4 | Minor | Compared means show no scored/total | TD-120 (6) |
| 5 | Minor | Consumption listed only the reference runs | Fixed: every run |
| 6 | Minor | A DeepEval case that became an abstention was listed as lost | Fixed |
| 7 | Minor | «+0,00» / «-0,00», equal two-decimal values flagged | Fixed: three decimals, no signed zero |
| 8 | Minor | Footer names KAN-5 and KAN-6 | Kept for the mockup; the procedure to add a run updates it |
| 9 | Minor | Reports and task checkboxes missing | Completed in this folder and `tasks.md` |
| 10 | Question | «29/32» counts abstention scores, which the screen otherwise excludes (it says «Incluye abstenciones», design decision 8) | **Open: owner decision** |

## Second pass: PASS WITH GAPS (no blocker, no major)

Closed: 1, 2, 5, 6 and the signed zero of 7. Remaining minors raised then, and what was done after that pass (not re-reviewed): the procedure now states the TD-120 (6) precondition; the review table shows three decimals; a note says which errors are classified; screenshots retaken. Still open: the consumption table identifies a run by engine and date only (with TD-120 (6)), and question 10.
