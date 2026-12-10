# Frozen protocol of the measurement (written before any arm was run)

Date: 2026-12-09. Nothing below was changed after seeing a result of the comparison; if it has to change, a new version of this file is written with the reason, and the held-out part is not run until then.

- Design with the criteria (D1 to D8): `design.md`, SHA-256 `b8abe2b1eb8f2bb9478d51c34e5de4295a1e3ec92fd85bab69f8e1fc781c0df1`.
- Golden set `v0.3-draft` digest (version, cases and corpus): `a7330da05da82b1afd80f23f9a3aecb9d79c78530a160db378a83276f4e89c8e`.
- Comparison command: `backend/tests/evaluation/context_comparison.py` (constants `MIN_SIZES`, `NET_GAIN`, `MAX_SIGN_P`, `PRECISION_DROP`, `LATENCY_ALLOWANCE_MS`, `V3_GRID`), SHA-256 `2ed1fe2e4c375bdc547ffadf3646e2ef78d17c4e77143bcbe6e08490a4912b94`.
- Sizes: development 16 follow-ups, 8 independent, 6 unanswerable with history; held-out 24, 12, 10; limits 10 (reported apart).
- Criteria (held-out, counted in cases): follow-ups Hit@5 net gain >= 5 and sign-test p <= 0.05, Hit@1 net >= 0, precision drop <= 0.03; no-history rankings identical; independent: at most 1 lost at Hit@5 and 1 at Hit@1; unanswerable with history: at most baseline + 1 above the threshold; isolation 0; model calls 0; latency delta <= 30 ms. Development uses net gain >= 3 and no sign test, for selection only.
- Selection: among the variants that meet the development criteria, the largest net gain of follow-ups at Hit@5, ties V1 then V2 then V3; none: stop, the held-out part is not run, the capability stays off.
- V3 constant: grid 0.45, 0.50, 0.55, 0.60; highest net gain of V3 on development follow-ups with at most 1 lost independent development case; ties the lowest value.
- Held-out: run once, for the chosen variant, with the lock file of the command.
- Top-k 5, threshold 0.3, embedder `paraphrase-multilingual-MiniLM-L12-v2`, local, fake model.

## Version 2 (2026-12-10) - harness corrections only

Reason: the final adversarial review found three defects in the harness (not in the criteria): (1) the V3 constant never reached the service, so the 2026-12-10 sweep ran four times at 0.50; (2) the isolation and model-call criteria were attached to the baseline arm only and could not fail; (3) the command digest above no longer matched because `exclusive_database` (one run at a time per database) was added after freezing. Corrected with tests first (`_failing_run_harness_wiring.txt`) and mutation checks (`_mutation_wiring.txt`).

Unchanged: every criterion, size, threshold, selection rule, the V3 grid, the dev/held-out split, top-k 5, threshold 0.3, the embedder and the golden set. The held-out part has not been run.

- `design.md` SHA-256 (unchanged): `b8abe2b1eb8f2bb9478d51c34e5de4295a1e3ec92fd85bab69f8e1fc781c0df1`.
- Golden set digest (unchanged, re-verified in Docker): `a7330da05da82b1afd80f23f9a3aecb9d79c78530a160db378a83276f4e89c8e`.
- Comparison command, version 2: SHA-256 `4c4f69ac050d3ab9fe44725997308682cb737de1c65aa028953e050233d7f2e7`. Every report header from now on records `command_sha256` and `protocol: 2`.
- The reports `2026-12-10-context-dev-e7a52ca-wip-v3sim*.md/.json` (protocol 1) are kept as evidence but superseded: valid for `none`, V1, V2 and V3 at 0.50 only; the isolation and model-call lines are not evidence. The corrected sweep uses the revision tag `e7a52ca-wip-p2`.
- Latency stays an unreliable measure (fixed arm order, warm-up); its criterion is not changed.
