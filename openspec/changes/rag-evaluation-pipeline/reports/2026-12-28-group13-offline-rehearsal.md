# Group 13: offline checks and rehearsal (2026-12-28)

No provider call, no key, ledger unchanged (687 authorised, 680 spent). Code not yet committed.

## Bodies of the two models

`verify_models.py` in `aeval-frozen/ragas:4c95347` (dependencies only; the code is mounted from the worktree), `--network none`: all checks passed. 38 pairs of requests (both stages) byte identical, the address differing only in the model; `maxOutputTokens` 4096. `diagnose.py` sent 40 (stage 1) and 136 (stage 2) requests in the order of the arms. Only `127.0.0.1` was contacted. `verify_formats.py` and `verify_offline.py` still pass.

## Rehearsal of both stages (host command, internal network, stand-in)

| Run | Stand-in | Requests | Reading |
|-----|----------|----------|---------|
| stage 1 | current model cut | 30 | `meets`; stage 2 pending |
| stage 1 | both answer | 40 | `inconclusive` |
| stage 1 | current cut, refused after 25 | 31 (exit 1) | `inconclusive` |
| stage 2 | expected judgements | 136 | `meets` |
| stage 2 | accepts everything | 136 | `does not meet`, semantic |
| stage 2 | 4 answers cut | 134 | `does not meet`, technical |

Marks of a rehearsal are written by `rehearse_validation.py`; in stage 1 the stand-in states no listed claim, so only the outcomes are rehearsed. Containers and networks were the same before and after.

## Archived evidence

`comparison-1` and `validation-1` read with the parametrised readers give `reading.json` files equal to the archived ones.

## Gates

`pytest tests/unit`: 3752 passed (rerun on the final state), 124 skipped, 3 failed and 4 errors (the known limits of this host: `test_worker_health`, `test_worker_settings`, the extreme-input parameters of `test_practice_rules` and `test_signal_rules`). `ruff check --no-cache`, `ruff format --check`, `openspec validate --strict`: clean.
