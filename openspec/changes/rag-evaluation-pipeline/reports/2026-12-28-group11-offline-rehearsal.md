# Group 11: offline evidence of the format validation (2026-12-28)

Base `d3c1110`, branch `feature/rag-eval-format-validation`, uncommitted. Image `aeval-frozen/ragas:d3c1110`, code mounted read only. No Gemini request. Failing runs before the implementation: `group11-red.txt`.

## Request bodies (`verify_formats.py`, `--network none`)

Every request of the three metrics differs between the formats only in `tools`, `toolConfig`, `generationConfig.responseMimeType` and `generationConfig.responseSchema` (38 requests compared). `diagnose.py` sends 40 (`--compare-formats`) and 136 (`--validate-format`) requests in the order of the arms. Hosts contacted: `127.0.0.1` only.

## Rehearsal through the host command (stand-in, internal network)

| Scenario | Requests | Attempts | Reading |
|---|---|---|---|
| `--oracle expected` | 136 | 80 scored | `meets`, 54 of 54 verdicts |
| `--oracle accepting` | 136 | 80 scored | `does not meet` (controls, `ans-ia06`), 44 of 54 |
| `--cut 4` | 134 | 4 unusable | `does not meet` |
| `--unusable 3` | 134 | 3 unusable | `does not meet` |
| `--fail-after 9` | 15 | 5 scored, 3 lost, 72 not sent | `inconclusive` |

The stand-in answers with the listed claims word for word: it shows the mechanics, not what a model extracts. Docker containers, images, volumes and networks unchanged; the pipeline ledger unchanged by the rehearsals (547 authorised, 527 spent).

## Gates

Unit: 3667 passed, 124 skipped, 3 failed and 4 errors, the known limits of this host (`test_worker_*`, two extreme-input parameters). `mypy --strict` (worker image): no issues in 556 files. `ruff check --no-cache`, `ruff format --check`, `openspec validate --strict`: clean. `verify_offline.py`: all checks passed.

## Repeated with the criteria of decisions 28 and 29 (same day, supersedes the table above)

| Scenario | Requests | Attempts | Reading | Faults that decide |
|---|---|---|---|---|
| `--oracle expected` | 136 | 80 scored | `meets`, 52 of 52 verdicts | 0 of 0 |
| `--oracle accepting` | 136 | 80 scored | `does not meet`, 42 of 52 | 12 of 24 |
| `--cut 4` | 134 | 4 unusable | `does not meet` | 2 of 4 |
| `--unusable 3` | 134 | 3 unusable | `does not meet` | 1 of 3 |
| `--fail-after 9` | 15 | 5 scored, 3 lost, 72 not sent | `inconclusive` | 0 of 0 |

Unit: 3678 passed, 124 skipped, the same 3 failures and 4 errors of this host. `mypy --strict`: no issues in 556 files. Lint, format, `verify_offline.py`, `verify_formats.py` and `openspec validate --strict`: clean. Docker resources and ledger unchanged.

## Repeated after decision 30 (same day, final state of the code)

Same five scenarios, same readings and counts as the table above. Unit: 3686 passed, 124 skipped, the same 3 failures and 4 errors of this host. `mypy --strict` (556 files), lint, format, `verify_offline.py`, `verify_formats.py` (38 request pairs, 40 and 136 requests) and `openspec validate --strict`: clean. Extra check: with the report failing to be written for the first three attempts, the validation still ends with exit 0, 136 requests and complete files (the change in `diagnose.py` has no unit test, the script cannot be imported on the host; this check stands for it). Docker resources and ledger unchanged.
