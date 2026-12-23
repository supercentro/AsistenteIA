# RAGAS baseline: GO / NO-GO

> The run was authorised and made on 2026-12-22: see `2026-12-22-baseline-results.md`. This note stands as
> what was known before it.

**GO to run the baseline once the owner authorises it.** No judge request has been made for it and nothing is
authorised (`baseline-ledger.json`: 0 authorised, 0 spent). It supersedes the preparation note of the same
day, written before the references were approved.

## Ready
- 32 of 32 references and the standalone questions approved by the owner (`v0.2-refs-3`); `follow-03` marked
  as partly covered by the material.
- Scoring input `2026-12-22-scoring-input-baseline.json`: 32 cases, 0 excluded, answers and blocks equal to the
  export of 2026-12-21, golden set digest `568aef76a3d0`. It replaces that export.
- Independent review 5: PASS WITH GAPS, no blocker or major; its minor findings were then fixed and not
  re-reviewed.
- Stand-in rehearsal on the final code and input: 160 requests, 28 cases in the means and 4 abstentions apart
  (`ans-ia06`, `ans-hi05`, `follow-01`, `follow-02`), self-comparison without flags. Not results.
- The command below, run without network, with a dummy key and a copy of the ledger: plans 160 and is
  refused for lack of authorisation, leaving no run directory.

## Budget
| Item | Requests |
|---|---|
| Generator | 0 |
| Judge: 32 cases x 5 (faithfulness 2, relevancy 1, coverage 2) | 160 |
| Cap, retries included | 200 |

Proposed `authorised_total`: 200. The spike needed 2 retries in 150 requests. At least 16 minutes of pacing,
so it runs in the background: a killed process spends the whole 200 and leaves no report, and a resume needs a
new total with the same label, input and model. An invalid key or an exhausted quota stops after 3 failed
calls but uses up the total. Free-tier limits read on 2026-11-22 (15 per minute, 500 per day) not checked
again; 170 judge requests were already spent on 2026-12-22.

## What the baseline will and will not say
- It is also the first run of reference coverage with the real judge. No repeat noise is measured for it, so
  any later difference is marked for review. Read its traced claims before quoting the means.
- Coverage says nothing of added or wrong statements; faithfulness was not tried against subtle errors;
  relevancy is informative only; many cases have a one-claim reference (TD-118).
- Comparable only with runs of the same golden set, references, judge, tool version, settings and endpoint.

## Command (Git Bash, after the authorisation)
`<backend>` is `backend/` of the worktree and `<reports>` this folder; `GOOGLE_API_KEY` comes from the
environment and is never written down.
```bash
MSYS_NO_PATHCONV=1 docker run --rm -e GOOGLE_API_KEY -v <backend>:/b:ro -v <reports>:/ledger -e PYTHONPATH=/b:/b/evaluation -w /b/evaluation asistenteia-ragfw-judge python score.py full --input /ledger/2026-12-22-scoring-input-baseline.json --out /ledger/baseline --max-requests 200 --allow-real-judge --ledger /ledger/baseline-ledger.json --revision de8f60a-wt-1a10ec1efa
```
The label changes if any file of `evaluation/*.py` or `tests/evaluation/judge/*.py` changes before the run.
