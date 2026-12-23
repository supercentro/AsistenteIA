# Spike readiness: GO / NO-GO

**Updated 2026-12-22 after the adversarial review (verdict FAIL; see `2026-12-22-adversarial-review.md`).
Recommendation: NO-GO today. GO once the conditions below are met.**

## Gates

| Gate | State | Evidence |
|---|---|---|
| G1 install | Passed | `ragas==0.4.4` locked in `backend/evaluation/uv.lock` (needs `langchain-community<0.4` and `instructor[google-genai]`); `pip-audit`: no known vulnerabilities; `backend/pyproject.toml` and `backend/uv.lock` unchanged |
| G2 counting | Passed against a stand-in | Requests received = requests counted; cap and two-failure stop close; one attempt per call |
| G3 privacy | Passed against a stand-in | `RAGAS_DO_NOT_TRACK=true`; with no network, the only host looked up or contacted was `127.0.0.1` |
| G4 Spanish, G5 stability, G6 discrimination | Not measured | Need the real model |

The stand-in imitates the response shape of the API. That the real API accepts the schemas RAGAS sends
is not verified; the two-failure stop bounds that risk to 2 requests.

## Conditions for GO
1. The owner validates at least the 10 spike cases: `ans-ia03`, `ans-ia04`, `ans-bd03`, `ans-bd04`,
   `ans-hi03`, `ans-hi04`, `ans-hi08`, `follow-05`, `follow-07`, `follow-08` (with the standalone question of the three follow-ups; rows of
   `reference-answers.md`). Without them correctness is not scored and G4 fails. The 4 unfaithful
   controls are in `backend/tests/evaluation/spike_v0_2.json`.
2. The approved texts are written to `references/v0.2.json` and the input is exported again (steps 0 and 1 of the development guide); the export must print the approved count. A real run refuses any other input.
3. The second review (1 major) is addressed; its confirmation by an independent reviewer is pending for archive.
4. The owner authorises the requests by setting `authorised_total` to 165 in `reports/judge-ledger.json`.

## Budget

| Item | Requests |
|---|---|
| Generator | 0 |
| Judge: 10 cases x 7 x 2 passes | 140 |
| Judge: 4 controls x 2 | 8 |
| **Planned** | **148** |
| Ceiling | 165 |

About 15 minutes at one request every 6 s. Free-tier limits read on 2026-11-22 (15 per minute, 500 per
day) may have changed. Judge tokens are unknown until the run. A `503` or `504`, as on 2026-11-23,
stops the run after two in a row and the authorisation is used up.

Later, if the spike passes: baseline 224 (ceiling 250); optional repeat 224; optional latency and token
run 45 generator requests (ceiling 50).

## Limits to accept with the GO
The judge is the generator model; the earlier owner labels have no negative case; correctness in F1
against short references penalizes extra true details (TD-118). Task 7.7 stays open until the second review.
