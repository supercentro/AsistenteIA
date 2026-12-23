# Spike: GO / NO-GO after review 4 (supersedes 2026-12-22-spike-go-no-go.md)

**GO, technically, for a new spike run. It needs a new authorisation: none is in force.**
**Adopting RAGAS stays NO-GO** until G4, G5 and G6 are measured.

## State
- G1 passed; G2 and G3 passed against a local stand-in. G4, G5, G6 not measured (the first run stopped at
  20 requests on provider failures).
- Reviews: no open blocker or major (review 4 and its confirmation: `2026-12-22-review-4-fixes.md`).
- Code label `de8f60a-wt-1e8f8efc74`: first 10 hex digits of the SHA-256 of
  `evaluation/*.py tests/evaluation/judge/*.py` concatenated, in `backend/` (uncommitted code).
- Dry run of the command below with this code, `--network none`, a dummy key and a copy of the ledger:
  checks and reservation passed, 6 failed connections (3 calls, each retried), stop, gates not measured,
  settled. The real ledger was not touched.
- The first run has no `run.json` and cannot be resumed: this run starts from zero.

## Budget
| Item | Requests |
|---|---|
| Generator | 0 |
| Judge: 10 cases x 7 x 2 passes, plus 4 controls x 2 | 148 |
| Cap (retries included) | 165 |

`authorised_total` must be **185** (20 spent + 165); only the owner changes it, or says to.
About 15 minutes or more. Free-tier limits read on 2026-11-22 (15 per minute, 500 per day) not checked again.

## What to expect
- The cap leaves 17 requests for retries. The first run lost 4 of 20 (a small sample); at that rate about
  30 retries would be needed, so **the run may well be cut by the cap before finishing**.
- A cut run is continued with `--resume`, which needs a second authorisation: a new total of at least the
  `spent` of then plus the new cap. Only what was lost or cut is requested.

## Limits to know before deciding
- A request rejected with a non-transient status (for example `403`) is kept as an unusable result: after
  such rejections, start a new run instead of resuming (TD-118 (15)).
- Resume only the last run of a chain (TD-118 (14)).
- A pass means: feasible in Spanish, repeatable at a near-deterministic setting, and able to detect gross
  contradictions. It does not mean the figures measure quality (TD-118).
- The free tier may use the content, which is fictitious (TD-063).

## Command (after authorisation)
With `GOOGLE_API_KEY` in the environment:

```bash
docker run --rm -e GOOGLE_API_KEY -v <worktree>/backend:/b:ro -v <change>/reports:/ledger -e PYTHONPATH=/b:/b/evaluation -w /b/evaluation asistenteia-ragfw-judge \
  python score.py spike --plan /b/tests/evaluation/spike_v0_2.json --input /ledger/2026-12-22-scoring-input-spike.json --out /ledger/spike --max-requests 165 --allow-real-judge --ledger /ledger/judge-ledger.json --revision de8f60a-wt-1e8f8efc74
```
