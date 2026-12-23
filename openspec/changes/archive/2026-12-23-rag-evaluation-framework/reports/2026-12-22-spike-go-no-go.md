# Spike: definitive GO / NO-GO (supersedes 2026-12-21-spike-go-no-go.md)

**GO, technically.** It runs only after the owner authorises the requests and says where the key comes from.

## State
- G1 passed; G2 and G3 passed against a local stand-in. G4, G5, G6 are what the spike measures.
- 10 references and 3 standalone questions approved by the owner on 2026-12-22.
- Input: `2026-12-22-scoring-input-spike.json` (same answers, blocks and ranks as the earlier export).
- Dry run in real mode, no network, dummy key: checks and reservation passed, 2 failed connections, stop.
- Reviews: no open blocker or major. Code revision label: `de8f60a-wt-46be7b88d2` (uncommitted).

## Budget
| Item | Requests |
|---|---|
| Generator | 0 |
| Judge: 10 cases x 7 x 2 passes | 140 |
| Judge: 4 controls x 2 | 8 |
| **Planned** | **148** |
| Cap | 165 |

About 15 minutes. Free-tier limits read on 2026-11-22 (15 per minute, 500 per day) were not checked again.

## Risks accepted with the GO
- That the real API accepts these requests is not verified; if it does not, 2 requests are sent, the run
  stops and the authorisation is used (the status and message are kept in the trace).
- The free tier may use the content, which is fictitious (TD-063).
- A pass means: feasible in Spanish, repeatable at a near-deterministic setting, and able to detect gross
  contradictions. It does not mean the figures are a measure of quality (TD-118).

## Command (after authorisation)
`authorised_total` in `judge-ledger.json` set to 165, then, with `GOOGLE_API_KEY` in the environment:

```bash
docker run --rm -e GOOGLE_API_KEY -v <worktree>/backend:/b:ro -v <change>/reports:/ledger -e PYTHONPATH=/b:/b/evaluation -w /b/evaluation asistenteia-ragfw-judge \
  python score.py spike --plan /b/tests/evaluation/spike_v0_2.json --input /ledger/2026-12-22-scoring-input-spike.json --out /ledger/spike --max-requests 165 --allow-real-judge --ledger /ledger/judge-ledger.json --revision de8f60a-wt-46be7b88d2
```
