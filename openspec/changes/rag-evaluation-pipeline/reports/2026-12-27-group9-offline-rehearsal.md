# Group 9: offline rehearsal (2026-12-27)

Fake models, `--internal` network, no key, no provider request. Images `aeval-frozen/*:d331c0f` (dependencies
only; the code is mounted from the checkout). Containers, networks and volumes were the same before and
after; `pipeline-ledger.json` and `pipeline-runs.json` did not change.

| Step | What was simulated | Observed |
|---|---|---|
| A | Answer calls 3, 7 and 8 fail | `ans-ia03` recovered on attempt 2; `ans-ia07` failed twice; answers stage failed; 47 requests; no judge started |
| B | Resume, first two RAGAS outputs unusable | 1 answer asked; all stages done; 193 requests; `ans-ia01` faithfulness unusable twice, each with its kept output and request record; no output kept for any scored metric |
| C | Diagnostic, two unusable outputs | 10 requests; `follow-02` `reproducible`, `ans-hi04` `not reproduced` (stand-in figures, no meaning about the model) |

Request log after B: 48 answer requests (45 `ok`, 3 `TimeoutError`), with attempt numbers 1 and 2.

## Defects the rehearsal found, fixed test first

1. A resume had a margin of 75, above the 50 the harness accepts: the answers stage was refused. The
   allowance is now bounded to 50.
2. The diagnostic command crashed with `UnicodeEncodeError` on a Windows console when printing the
   progress bars of the container. It prints only its own lines.

## Request bodies

With `--network none`, the bodies both judges send to the stand-in while scoring the input of pilot run 1
hash the same before and after the change (RAGAS 160 requests `e9aafe5c…`, DeepEval 32 `c8ef11a8…`).
`verify_offline.py` of both images: all checks passed.
