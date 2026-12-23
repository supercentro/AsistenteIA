# Step 7.3 and 7.4 - Manual verification (no real provider call)

No endpoint changes, so curl does not apply. **E2E: not applicable**, no frontend or user-facing change.

| Command | Result |
|---|---|
| `python -m tests.evaluation --mode retrieval` (twice, real embedder) | exit 0, identical rows |
| `python -m tests.evaluation.judge export` on the baseline file | 32 cases, 0 excluded, 0 approved references |
| `docker build -f backend/evaluation/Dockerfile` | builds |
| `verify_offline.py` with `--network none` | requests counted 7/7, 3/3, 2/2; only `127.0.0.1` contacted |
| `score.py spike --stub-url` (input copy with every reference filled, not committed) | 148 requests; G4, G5 pass; G6 fails, as expected of a stub that always answers 1.00 |
| `score.py full` without key, without `--allow-real-judge`, without `--ledger`, with a non-loopback stub | refused, exit 2, no request |
| `judge compare` of a report with itself | exit 0, nothing flagged |
| `judge contrast` on a stub report and the owner's labels | runs; 0 rows and 0 negatives on the spike cases |

Not run: the real-provider form of the documented commands (not authorised).
